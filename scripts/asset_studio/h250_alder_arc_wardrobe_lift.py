"""H250 Alder Arc: manually lowered high wardrobe rail.
Functional references only; model proportions, materials and details are original:
https://www.hafele.com.de/en/product/wardrobe-lift-with-integrated-damper-for-internal-cabinet-width-750-1160-mm/P-00926004/
https://www.hafele.co.uk/en/product/pull-down-wardrobe-rail-for-installed-height-850-mm-2004/P-00925965/
Two independent side housings pin counterbalanced-form arms and the level crossbar.
A freely hanging central pull with an alder palm sleeve works from below.
Cabinet, hangers and garments are photographic witnesses only. Geometry models the
mechanism and its envelope, not the engineering, mass rating or a certified damper.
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

ASSET="H250";STEM="h250-alder-arc-wardrobe-lift";M=.001;TAU=math.tau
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

L=445.;UP=math.radians(14.);DOWN=math.radians(104.);AX=np.array((0.,137.,1500.));WALL=440.
BAR=12.45;MOUNT_A=425.90;ARM_OUT=425.30;ARM_IN=406.25;SHAFT=8.48;ARM_HOLE=8.88
MATS={
    "cocoa":("Alder Arc / fine umber mineral housing",(.119,.090,.073),.62,.0,"cocoa"),
    "ochre":("Alder Arc / muted bronze powder-coated lift arms",(.332,.210,.126),.49,.0,"ochre"),
    "brass":("Alder Arc / satin dark champagne tube",(.397,.284,.174),.355,.0,"brass"),
    "metal":("Alder Arc / brushed fastener steel",(.267,.240,.206),.377,.0,"metal"),
    "shadow":("Alder Arc / hush graphite bush and collars",(.061,.050,.044),.55,.0,"shadow"),
    "alder":("Alder Arc / oiled golden alder grip",(.437,.234,.105),.534,.0,"alder"),
    "edge":("Alder Arc / warm satin end caps",(.224,.179,.141),.56,.0,"edge"),
}
def rot(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray(((1.,0.,0.),(0.,c,-s),(0.,s,c)))
def bar_center(theta):
    return AX+rot(theta)@np.asarray((0.,0.,L))
B0=bar_center(UP)
def piece(vf,shift=(0.,0.,0.),m=None,kind=0):
    V,F=vf
    Q=V.copy() if m is None else V@np.asarray(m).T
    v,f=data(Q+np.asarray(shift),F)
    if kind==1:U=stack(V[:,0]/39.+.5,np.arctan2(V[:,2],V[:,1])/TAU+.5)
    elif kind==2:U=stack(np.arctan2(V[:,1],V[:,0])/TAU+.5,V[:,2]/53.+.5)
    else:U=stack(V[:,1]/64.+.5,V[:,2]/171.+.5)
    return v,f,U
def roundx(pp,N=128,loop=False):
    # Axial metric turn: profile x,r or x,(r_y,r_z); both tube ends exist.
    a=np.arange(N)*TAU/N;v=[];f=[]
    for x,r in pp:
        y,z=(r,r) if np.isscalar(r) else r
        v.extend(stack(x+0.*a,y*np.cos(a),z*np.sin(a)))
    for j in range(len(pp) if loop else len(pp)-1):f+=rows(j*N,((j+1)%len(pp))*N,N)
    if not loop:f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return data(v,f)
def horn(contour,x0,x1,hole,bevel,center=0.,join=None):
    # A constant-radius bearing wall plus rounded face bevel and lead-in.
    n=len(contour);Q=unit(contour);r=np.linalg.norm(contour,axis=1)
    assert (np.diff(np.unwrap(np.arctan2(Q[:,1],Q[:,0])))>0).all()
    E=Q.copy();seam=abs(contour[:,1]+center-join)<1.e-8 if join is not None else (Q[:,0]>2.)
    E[seam,0]=np.sign(contour[seam,0]);E[seam,1]=0.
    def outer(d):return contour-E*d
    def inner(d):return Q*(hole+d)
    b=bevel;T=[
       (x0+.47,inner(0.)),(x0+.14,inner(.12)),(x0,inner(.35)),(x0,outer(b)),
       (x0+.21*b,outer(.52*b)),(x0+.54*b,outer(.19*b)),(x0+b,outer(0.)),
       (x1-b,outer(0.)),(x1-.54*b,outer(.19*b)),(x1-.21*b,outer(.52*b)),
       (x1,outer(b)),(x1,inner(.35)),(x1-.14,inner(.12)),(x1-.47,inner(0.))
    ]
    v=np.vstack([stack(x+0.*r,O[:,0],O[:,1]+center) for x,O in T]);f=[]
    for j in range(len(T)):
        row=rows(j*n,((j+1)%len(T))*n,n)
        if join is not None and 3<=j<=9:row=[q for i,q in enumerate(row) if not(seam[i] and seam[(i+1)%n])]
        f+=row
    return (v,f) if join is not None else data(v,f)
def arm_outline():
    a=np.linspace(-np.pi,0.,84,endpoint=False)
    low=stack(25.5*np.cos(a),25.5*np.sin(a))
    z=np.linspace(0.,L,181,endpoint=False)
    y=cubic(z,[0.,24.,47.,83.,122.,217.,334.,411.,L],
                  [25.5,25.2,23.3,19.72,17.71,15.40,14.65,16.69,19.40])
    top=np.linspace(0.,np.pi,81,endpoint=False)
    high=stack(19.40*np.cos(top),L+20.85*np.sin(top))
    return np.vstack((low,stack(y,z),high,stack(-y[:0:-1],z[:0:-1])))
def arm_with_two_bores():
    C=arm_outline();cut=217.;all_v=[];F=[];seen={}
    def partition(upper):
        lo=[]
        for a,b in zip(C,np.roll(C,-1,axis=0)):
            A=a[1]>cut;B=b[1]>cut
            if A==upper:lo.append(a)
            if A!=B:lo.append(a+(b-a)*((cut-a[1])/(b[1]-a[1])))
        A=np.asarray(lo);A=A[np.r_[True,np.linalg.norm(np.diff(A,axis=0),axis=1)>1.e-7]]
        center=L if upper else 0.
        A=A-np.asarray((0.,center))
        a=np.arctan2(A[:,1],A[:,0])
        ids=np.argsort(a);A=A[ids];a=a[ids]
        assert np.diff(a).min()>1.e-10
        return horn(A,ARM_IN,ARM_OUT,10.13 if upper else ARM_HOLE,1.72,center=center,join=cut)
    for v,f in (partition(False),partition(True)):
        idx=[]
        for V in v:
            k=tuple(np.round(V,8))
            if k not in seen:seen[k]=len(all_v);all_v.append(tuple(V))
            idx.append(seen[k])
        F.extend(tuple(idx[q] for q in face) for face in f)
    return data(all_v,F)
def housing_outline():
    a=np.arange(176)*TAU/176.-np.pi
    c=np.cos(a);s=np.sin(a)
    y=33.5*np.sign(c)*abs(c)**.59;z=-41.+92.5*np.sign(s)*abs(s)**.59
    q=np.argsort(np.arctan2(z,y));return stack(y[q],z[q])
def reflected(side):
    return np.diag((float(side),1.,1.))
def handle_grip():
    # Original turned solid alder sleeve with axial upper socket and rounded foot.
    v,f=roundx(((-43.,3.6),(-43.,13.8),(-42.56,16.5),(-40.,19.7),(-35.,22.4),
         (-25.,23.0),(-6.,22.7),(17.,22.4),(32.,19.7),(42.,15.9),(46.8,13.2),
         (48.,10.1),(48.08,6.8),(47.45,5.89),(36.0,5.89),(36.0,2.81)),128)
    return v[:,[1,2,0]],f
def screw():
    return roundx(((0.,1.18),(0.,2.0),(.14,2.25),(.50,3.36),(1.24,4.01),(2.06,4.6),
                   (2.17,4.81),(2.34,4.99),(2.57,4.56),(3.13,4.34),(3.35,2.0),
                   (3.35,1.19),(2.69,1.04)),80,True)
def design():
    arm=arm_with_two_bores()
    mount=horn(housing_outline(),MOUNT_A,439.82,8.82,3.17)
    shaft=roundx(((401.40,5.59),(401.59,7.67),(401.95,8.32),(402.34,SHAFT),(437.17,SHAFT),
                  (438.10,8.11),(438.45,7.22),(438.62,6.30)),128)
    hub=roundx(((401.91,8.57),(401.91,13.70),(402.27,15.94),(403.16,17.52),(404.4,17.63),
                (405.71,16.80),(405.77,15.64),(405.77,8.68),(405.31,8.57)),128,True)
    gap=roundx(((425.35,8.63),(425.35,12.94),(425.50,13.73),(425.73,13.72),
                (425.86,12.99),(425.86,8.62),(425.59,8.59)),112,True)
    for si,tag in ((-1,"Left"),(1,"Right")):
        T=reflected(si)
        yield tag+"_Fixed_housing_true_bore","cocoa",piece(mount,AX,T),None
        yield tag+"_Fixed_steel_pivot","metal",piece(shaft,AX,T,1),None
        yield tag+"_Fixed_retaining_bezel","shadow",piece(hub,AX,T,1),None
        yield tag+"_Fixed_thrust_bush","edge",piece(gap,AX,T,1),None
        yield tag+"_Swing_bearing_lift_arm","ochre",piece(arm,AX,rot(UP)@T),None
        q=concat([piece(screw(),(423.2,dy,dz),None)[0:2] for dy,dz in ((23.7,-109.),(-23.7,-109.),(23.7,-75.),(-23.7,-75.))])
        yield tag+"_Fixed_four_installation_fasteners","metal",piece(q,AX,T),None
        adapter=roundx(((378.3,13.36),(378.62,14.32),(379.21,15.52),(380.41,16.34),
                       (384.43,16.59),(386.28,16.88),(401.1,16.94),(404.05,16.38),
                       (405.75,15.28),(406.10,14.66),(406.10,11.30),(400.08,10.60),
                       (394.03,10.51),(393.27,10.72),(392.75,12.79),(379.02,12.79)),104,True)
        yield tag+"_Rail_chamfered_end_boss","edge",piece(adapter,B0,T,1),None
        tenon=roundx(((399.66,8.75),(400.22,9.72),(401.63,9.73),(411.98,9.73),
                      (414.05,8.91),(414.56,7.43)),96)
        yield tag+"_Rail_registered_end_tenon","metal",piece(tenon,B0,T,1),None
    tube=roundx(((-392.13,11.16),(-392.12,11.90),(-391.70,12.31),(-390.54,BAR),
                  (390.54,BAR),(391.70,12.31),(392.12,11.90),(392.13,11.16),
                  (391.51,10.68),(389.48,10.61),(-389.48,10.61),(-391.51,10.68)),192,True)
    yield "Rail_hollow_round_clothes_tube","brass",piece(tube,B0,None,1),None
    collar=roundx(((-16.8,13.19),(-16.8,17.09),(-16.27,18.53),(-15.5,20.03),
                    (-13.0,20.70),(13.0,20.70),(15.5,20.03),(16.27,18.53),
                    (16.8,17.09),(16.8,13.19),(16.1,12.99),(-16.1,12.99)),144,True)
    yield "Pull_free_hanging_crown_collared","shadow",piece(collar,B0,None,1),None
    Z=np.array(((0.,0.,1.),(0.,1.,0.),(1.,0.,0.)))
    rod=roundx(((-371.60,4.12),(-371.20,4.62),(-364.60,5.23),(-47.,5.23),
                  (-34.,5.41),(-26.8,6.04),(-21.5,7.34),(-20.25,8.01),(-20.31,3.00)),120)
    yield "Pull_satin_vertical_rod","brass",piece(rod,B0,Z,2),None
    yield "Pull_solid_turned_alder_palm_grip","alder",piece(handle_grip(),B0+np.array((0.,0.,-410.7)),None,2),None

def act_group(name):
    if "_Swing_" in name:return "arm"
    if name.startswith("Rail_") or "_Rail_" in name:return "rail"
    if name.startswith("Pull_"):return "pull"
    return "fixed"
def posed(v,kind,theta):
    if kind=="arm":return (v-AX)@rot(theta-UP).T+AX
    if kind in ("rail","pull"):return v+bar_center(theta)-B0
    return v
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
    rng=np.random.default_rng(250+len(k))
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
    u=a.uv_layers.new(name="Alder arc / metric grain and powder-coat UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Stowed wardrobe rail with separate pinned side arms and hanging pull. Cabinet and apparel are presentation only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        k0=act_group(name);o["motion_group"]=k0
        if k0=="arm":o["pivot_world_m"]=(AX*M).tolist();o["hinge_axis_xyz"]=[1.,0.,0.]
        if k0 in ("rail","pull"):o["rail_center_stowed_m"]=(B0*M).tolist()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H250 BUILD COMPLETE",out,flush=True)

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
def cut_yz(T,x):
    # Every contour derives from actually reopened/exported triangles.
    T=T[(T[:,:,0].min(axis=1)<x)&(T[:,:,0].max(axis=1)>x)]
    v=[]
    for i,j in ((0,1),(1,2),(2,0)):
        L=T[:,i];R=T[:,j];a=(L[:,0]<x)!=(R[:,0]<x)
        l=L[a];r=R[a]
        p=l+(r-l)*((x-l[:,0])/(r[:,0]-l[:,0]))[:,None]
        v.append((a,p[:,1:]))
    rows0=[[] for _ in range(len(T))]
    for a,p in v:
        for j,k in zip(np.flatnonzero(a),p):rows0[j].append(k)
    return np.asarray([q for q in rows0 if len(q)==2 and np.linalg.norm(q[0]-q[1])>1.e-6])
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
def check_motion(Q):
    facts={};watch=[];AA=(UP,DOWN)
    A=lambda n:Q[n][0]
    T=lambda n:Q[n][2]
    top=B0
    tube=Q["Rail_hollow_round_clothes_tube"]
    C=.5*(tube[0].max(axis=0)+tube[0].min(axis=0))
    assert np.linalg.norm(C-top)<.035 and 783.5<np.ptp(tube[0][:,0])<785.4,(C,np.ptp(tube[0][:,0]))
    axis=T("Rail_hollow_round_clothes_tube")
    collar=T("Pull_free_hanging_crown_collared")
    grip=T("Pull_solid_turned_alder_palm_grip")
    collar_gap=[];sweep=[[],[]];two=[];hole=[];bind=[];count=0
    for x in (-15.7,-4.81,1.19,7.37,15.61):
        collar_gap+=gaps(cut_yz(collar,x),cut_yz(axis,x),C[1:],43,.50,.72,"pull collar on rail",x,True)
    # Actual bore statements are sampled at each end of each bushing, and at
    # every position of the two arms. The transverse pin and end tenon are
    # separate part meshes, not illustrative cylinders in the audit.
    for si,tag in ((-1,"Left"),(1,"Right")):
        F=T(tag+"_Fixed_steel_pivot");H=T(tag+"_Fixed_housing_true_bore")
        M=T(tag+"_Swing_bearing_lift_arm");E=T(tag+"_Rail_registered_end_tenon")
        S=T(tag+"_Fixed_four_installation_fasteners");N=T(tag+"_Rail_chamfered_end_boss")
        AA0=np.abs(A(tag+"_Swing_bearing_lift_arm")[:,0]);HH=np.abs(A(tag+"_Fixed_housing_true_bore")[:,0])
        ax=float(HH.min()-AA0.max());assert .575<ax<.624,(tag,ax)
        beyond=WALL-float(HH.max());assert .165<beyond<.195,(tag,beyond)
        for x in (426.83,429.25,435.43,436.09):
            hole+=gaps(cut_yz(H,si*x),cut_yz(F,si*x),AX[1:],39,.300,.365,"housing and pivot",(tag,x))
        for x in (381.2,386.44,390.08,391.67):
            bind+=gaps(cut_yz(N,si*x),cut_yz(axis,si*x),C[1:],43,.30,.57,"tube end receiver",(tag,x),True)
        pivot=[(x,cut_yz(M,si*x),cut_yz(F,si*x)) for x in (407.27,411.29,417.36,423.46)]
        bearing=[(x,cut_yz(M,si*x),cut_yz(E,si*x)) for x in (407.72,409.16,411.39)]
        screws=[(cut_yz(M,si*x),cut_yz(S,si*x)) for x in (423.66,424.17,424.76,425.20)]
        for t in np.linspace(UP,DOWN,19):
            C0=bar_center(t);D=C0-top
            for x,m,f in pivot:
                q=np.c_[np.zeros(m.reshape((-1,2)).shape[0]),m.reshape((-1,2))]
                r=posed(q,"arm",t)[:,1:].reshape(m.shape)
                sweep[0]+=gaps(r,f,AX[1:],27,.34,.46,"lower pivot",(tag,float(np.degrees(t)),x))
            for x,m,f in bearing:
                q=np.c_[np.zeros(m.reshape((-1,2)).shape[0]),m.reshape((-1,2))]
                r=posed(q,"arm",t)[:,1:].reshape(m.shape)
                sweep[1]+=gaps(r,f+D[1:],C0[1:],25,.30,.48,"crossbar end tenon",(tag,float(np.degrees(t)),x))
            for m,s in screws:
                q=np.c_[np.zeros(m.reshape((-1,2)).shape[0]),m.reshape((-1,2))]
                r=posed(q,"arm",t)[:,1:].reshape(m.shape);assert not segment_cross(r,s),(tag,t,"fastener sweep")
                assert s[:,:,1].max()<AX[2]-68. or (r[:,:,1].min()>s[:,:,1].max()+16.)
                count+=1
            # The tube stays level, the grip stays vertical; all sweeps remain
            # inside sides, clear of rear furniture and overhead cap.
            last=np.vstack([posed(A(n),act_group(n),t)[::4] for n in Q])
            assert abs(last[:,0]).max()<WALL+.03 and last[:,1].max()<244. and last[:,2].max()<1970.
            assert 925.<last[:,2].min()<1502.
        two.append((ax,beyond))
    pull_rod=T("Pull_satin_vertical_rod")
    pocket=[];open_tube=[];P=C[:2]
    for z in C[2]+np.asarray((-370.75,-368.28,-365.35,-364.57)):
        pocket+=gaps(cut_yz(grip[:,:,[2,0,1]],z),cut_yz(pull_rod[:,:,[2,0,1]],z),P,33,.61,1.37,"alder sleeve true rod pocket",float(z))
    grip_top=float(A("Pull_solid_turned_alder_palm_grip")[:,2].max())
    insert=grip_top-float(A("Pull_satin_vertical_rod")[:,2].min())
    assert 8.93<insert<9.04,insert
    for x in (-388.8,-212.7,-40.1,35.1,240.5,388.9):
        X=cut_yz(axis,x)
        for a in (np.arange(31)+.443)*TAU/31.:
            p=radial(X,C[1:],np.array((np.cos(a),np.sin(a))))
            assert 10.597<p<10.622,(x,a,p)
            open_tube.append(p)
    v,p=bar_center(UP),bar_center(DOWN);drop=float(v[2]-p[2]);reach=float(v[1]-p[1])
    assert 538.2<drop<540.2 and 323.8<reach<325.1,(v,p,drop,reach)
    out=dict(stowed_bar_center_mm=v.tolist(),lowered_bar_center_mm=p.tolist(),
       vertical_drop_mm=drop,forward_projection_change_mm=reach,angles_degrees=[14,104],
       bilateral_rotation_positions=19,upper_and_lower_pivot_samples=sum(map(len,sweep)),
       lower_pivot_clearance_mm=[min(sweep[0]),max(sweep[0])],
       upper_tenon_radial_clearance_mm=[min(sweep[1]),max(sweep[1])],
       fixed_bore_clearance_mm=[min(hole),max(hole)],tube_axial_receiver_radial_fit_mm=[min(bind),max(bind)],
       collar_to_level_rail_gap_mm=[min(collar_gap),max(collar_gap)],
       arm_housing_advance_gap_mm=two[0][0],installed_side_wall_relief_mm=two[0][1],
       independent_section_fastener_sweep_collision_tests=count,
       full_span_true_tube_inner_diameter_mm=[2.*min(open_tube),2.*max(open_tube)],
       real_full_span_tube_inner_wall_probes=len(open_tube),alder_rod_insertion_mm=insert,
       alder_rod_radial_socket_clearance_mm=[min(pocket),max(pocket)])
    return out

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    G={n:k for n,k,_,_ in design()}
    Q={};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(G)==20
    info={}
    for o in parts:
        n=o.name.split(".")[0];k=G[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(e.vertices) for e in o.data.polygons]
        bad=topology(v,f);rev=normals(v,f);size=vol(v,f)
        assert bad==rev==0 and size>15. and np.isfinite(v).all(),(n,bad,rev,size)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();tf=[tuple(x.vertices) for x in o.data.loop_triangles]
        else:tf=[(p[0],p[i],p[i+1]) for p in f for i in range(1,len(p)-1)]
        Q[n]=(v,f,v[np.asarray(tf)])
        info[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=bad,reversed_shared_edges=rev,
                     volume_mm3=size,span_mm=np.ptp(v,axis=0).tolist(),material_key=k)
    A=check_motion(Q)
    r=dict(asset=ASSET,format=mode,mesh_inventory=info,installation_and_sweep=A,blender=bpy.app.version_string)
    j=json.dumps(r,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(j+"\n",encoding="utf8")
    print("H250 AUDIT PASS",mode,j,flush=True)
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


def smooth_prism(P,y0,y1,bev=3.):
    # A solid eased diagnostic cloth or cabinet hull. Center-weighted return
    # preserves clean boundaries without coincident duplicate ring samples.
    P=np.asarray(P);C=P.mean(axis=0);n=len(P);u=unit(P-C)
    v=[];f=[]
    for t,h in ((y0,bev),(y0+.4*bev,.33*bev),(y0+bev,0.),
                (y1-bev,0.),(y1-.4*bev,.33*bev),(y1,bev)):
        Q=P-h*u;v.extend(stack(Q[:,0],t+0.*Q[:,0],Q[:,1]))
    for i in range(5):f+=rows(i*n,(i+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    return data(v,f)
def rounded_rect(x0,x1,z0,z1,r,N=24):
    a=[np.linspace(k*np.pi/2.,(k+1)*np.pi/2.,N,endpoint=True) for k in range(4)]
    t=[(x1-r,z1-r),(x0+r,z1-r),(x0+r,z0+r),(x1-r,z0+r)]
    return np.vstack([stack(x+r*np.cos(q),z+r*np.sin(q)) for q,(x,z) in zip(a,t)])
def curve_tube(P,r,N=32):
    Q=np.asarray(P);f=[];v=[]
    T=unit(np.gradient(Q,axis=0))
    D=unit(np.cross(T,np.array((.62,.37,.78))))
    B=unit(np.cross(T,D))
    a=np.arange(N)*TAU/N
    for p,d,b in zip(Q,D,B):v.extend(p+r*(d*np.cos(a)[:,None]+b*np.sin(a)[:,None]))
    for n in range(len(Q)-1):f+=rows(n*N,(n+1)*N,N)
    f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return data(v,f)
def jac(x,w,h,y,z):
    # Separate wardrobe witness: rounded shoulders, tapered hem and collar.
    p=np.array(((-.09,0),(-.15,-.028),(-.24,-.035),(-.39,-.09),
      (-.54,-.26),(-.67,-.632),(-.63,-.72),(-.51,-.72),(-.39,-.39),
      (-.36,-.91),(-.26,-1.),(.25,-.998),(.35,-.934),(.38,-.39),
      (.53,-.722),(.639,-.708),(.672,-.63),(.544,-.263),(.397,-.103),(.236,-.045),
      (.148,-.028),(.08,-.007),(.028,-.095),(-.025,-.101)))
    q=np.roll(p,-1,axis=0);P=np.vstack((.76*p+.24*q,.24*p+.76*q)).reshape((2,len(p),2)).transpose(1,0,2).reshape((-1,2))
    P=P*np.asarray((w,h))+np.asarray((x,z))
    return smooth_prism(P,y-13.,y+13.,4.)
def installation(theta):
    B=bar_center(theta);z=B[2];y=B[1]
    wood=woven("Not exported / toasted smoked oak cabinet ends",(.176,.101,.050),.68,0.,"wood")
    inside=woven("Not exported / peat interior",(.052,.038,.032),.91,0.,"wood")
    cream=woven("Not exported / parchment khaki cloth",(.288,.198,.117),.87,.24,"shirt")
    sage=woven("Not exported / muted fir cloth",(.083,.162,.144),.91,.22,"shirt")
    wire=woven("Not exported / champagne wire hanger hook",(.315,.233,.127),.42,0.,"metal")
    W=[]
    def add(n,G,m):W.append(obj("Stage only / "+n,piece(G),[m]))
    # The wall panel is cropped in height, not into the pivot base; rear
    # quarter has a true furniture panel rather than a flat backdrop image.
    for si in (-1,1):
        T=reflected(si)
        V,F=smooth_prism(rounded_rect(440.,463.,880.,2023.,7.),-183.,247.,2.4)
        W.append(obj("Stage only / "+("near side" if si<0 else "far side"),piece((V,F),m=T),[wood]))
    add("partial back",smooth_prism(rounded_rect(-440.,440.,880.,1995.,5.),234.,252.,2.3),inside)
    V,F=smooth_prism(rounded_rect(-463.,463.,-183.,251.,6.),1995.,2027.,3.)
    V,F=data(V[:,[0,2,1]],F);add("oak top board",(V,F),wood)
    for x,g,m in ((-184.,1.,sage),(171.,.91,cream)):
        a=np.linspace(.16,4.49,111)
        # Hung at the true inner-crown tangent, not floating above the rail.
        # 17.3 mm bend minus 2.35 mm wire and 2.50 mm drop = 12.45 mm.
        P=stack(x+0.*a,y+17.3*np.cos(a),z-2.50+17.3*np.sin(a))
        sy=np.linspace(P[-1,1],y+5.,40)[1:];sz=np.linspace(P[-1,2],z-68.,40)[1:]
        P=np.vstack((P,stack(x+0.*sy,sy,sz)))
        add("real loose hanger hook",curve_tube(P,2.35),wire)
        # Collar rises to grasp a physically overlapping hanger shoulder.
        n=np.linspace(-1.,1.,164);X=x+n*101.*g;Z=z-66.-27.*abs(n)**1.13
        t=stack(X,y+5.+0.*X,Z)
        add("shaped rod hanger shoulder",curve_tube(t,5.62),wood)
        add("hung garment silhouette",jac(x,206.*g,458.*g,y+5.,z-72.),m)
        # A slim folded front facing reads as a jacket from the camera.
        b=np.linspace(0.,1.,127);Q=stack(x+3.+2.6*np.sin(b*3.),y-9.2-.3*b,z-111.-311.*g*b)
        add("unbranded fabric placket",curve_tube(Q,2.7),m)
    return W

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    t={"hero":math.radians(77.),"detail":math.radians(57.),"raised":UP,
       "lowered":DOWN,"use":math.radians(100.),"grip":math.radians(88.)}[view]
    d=t-UP
    for o in parts:
        group=act_group(o.name)
        if group=="arm":
            o.rotation_euler.x+=d
            o.location=Vector(tuple(rot(d)@np.asarray(tuple(o.location))+(AX-rot(d)@AX)*M))
        elif group in ("rail","pull"):o.location=Vector(tuple(np.asarray(tuple(o.location))+(bar_center(t)-B0)*M))
    witnesses=installation(t) if view=="use" else []
    bpy.context.view_layer.update()
    # A vertical charcoal plaster cyc wall connects cropped installation
    # views and keeps true warm powder coat distinguishable from the backdrop.
    bpy.ops.mesh.primitive_plane_add(size=9.,location=(0.,.790,1.6),rotation=(math.pi/2.,0.,0.))
    stage=bpy.data.materials.new("Stage only / dim cocoa charcoal plaster")
    stage.diffuse_color=(.026,.019,.018,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(.035,.024,.021,1.)
    p.inputs["Roughness"].default_value=.96;bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Raking amber window",(-1.05,-1.36,2.83),299.,.61,.82,(1.,.928,.840)),
        ("Oxidized brass edge",(.80,.37,2.55),185.,.53,.71,(1.,.884,.763)),
        ("Low muted slate fill",(.71,-1.27,1.43),65.,.46,.61,(.897,.944,1.)),
        ("Lower narrow handle bounce",(-.55,-.69,.89),34.,.32,.42,(1.,.950,.897)),
    ):
        d0=bpy.data.lights.new(name,"AREA");d0.shape="RECTANGLE";d0.energy=e;d0.size=w;d0.size_y=h;d0.color=col
        x=bpy.data.objects.new(name,d0);s.collection.objects.link(x);x.location=pos;aim(x,(0.,-.15,1.46))
    w=bpy.data.worlds.new("Stage only / soft dark window return")
    w.use_nodes=True;s.world=w;p=w.node_tree.nodes["Background"]
    p.inputs["Color"].default_value=(.395,.362,.343,1.);p.inputs["Strength"].default_value=.12
    d0=bpy.data.cameras.new("Alder Arc / portrait");d0.type="ORTHO";d0.clip_start=.004;d0.clip_end=15.
    o=bpy.data.objects.new("Alder Arc / portrait",d0);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(1.07,-2.37,2.10);aim(o,(0.,-.080,1.38));framed(o,parts,size)
    elif view=="raised":
        o.location=(.72,-2.67,2.38);aim(o,(0.,.007,1.66));framed(o,parts,size)
    elif view=="lowered":
        o.location=(-1.08,-2.50,1.94);aim(o,(0.,-.087,1.35));framed(o,parts,size)
    elif view=="use":
        o.location=(.90,-2.92,1.66);aim(o,(0.,-.084,1.46));framed(o,parts+witnesses,size)
    elif view=="grip":
        B=bar_center(t)*M;C=B+np.asarray((0.,0.,-.386))
        o.location=Vector(tuple(C+(.188,-.49,.105)));aim(o,C);d0.ortho_scale=.255
    else:
        C=np.asarray((.421,.134,1.50));o.location=Vector(tuple(C+(-.33,-.317,.112)));aim(o,C)
        d0.ortho_scale=.301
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
    print("H250 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","raised","lowered","use","grip"),nargs="?")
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
