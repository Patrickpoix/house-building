"""H281 Gorse Wake, original 48 mm (nominal) luggage loop strap with working digital cam.
Category: https://www.samsonite.co.uk/ta-revolution-luggage-strap-50mm--black/155590-1041.html
Camera and structure references, not copies:
https://churchproductsuk.co.uk/products/metal-cam-buckle-tie-down-straps-25mm-webbing-1m-5m-securing-luggage-trailer
https://support.seatosummit.com/hc/en-us/articles/39218765838356-How-do-I-thread-Tighten-or-loosen-the-cam-buckle-of-Tie-Down-Straps
A continuous web, captured under a real eccentric thumb leaf in the digital
neutral state. Not a strength test, use instruction or manufacturing design.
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

ASSET="H281";STEM="h281_gorse_wake_cam_luggage_strap";M=.001;TAU=math.tau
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

def ribbon(P,width,thick,nn=160):
    # Continuous solid orthogonal webbing, the transverse selvages and end caps are geometry.
    P=np.array(P,float);d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    t=np.unique(np.r_[np.linspace(0,d[-1],nn),d])
    y,z=[cubic(t,d,P[:,i]) for i in range(2)]
    N=unit(stack(-np.gradient(z),np.gradient(y)))
    a=np.arange(32)*TAU/32.;x=np.sign(np.cos(a))*abs(np.cos(a))**.242
    q=np.sign(np.sin(a))*abs(np.sin(a))**.466
    W=width*.5*(1.-.035*np.cos((t/d[-1])**3*TAU))
    v=stack(W[:,None]*x,y[:,None]+thick*.5*N[:,0,None]*q,z[:,None]+thick*.5*N[:,1,None]*q)
    f=[]
    for i in range(len(t)-1):f+=rows(i*len(a),(i+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)*len(a)-1,len(v)*len(a)-len(a)-1,-1))))
    uv=stack(np.broadcast_to(.5+.48*x,(len(t),len(a))),np.broadcast_to(t[:,None]/57.,(len(t),len(a))))
    return G(v.reshape((-1,3)),f,uv.reshape((-1,2)))


Z0=262.; PIV=np.asarray((0.,6.7,280.2)); OPEN=math.radians(33.)
MATS={
 "web":("Gorse Wake / terracotta and saffron webbing",(.295,.112,.062),.714,.294,"band"),
 "thread":("Gorse Wake / wheat lockstitch crown",(.469,.294,.154),.706,.317,"linen"),
 "frame":("Gorse Wake / earthy green cast buckle frame",(.079,.129,.105),.597,.057,"flap"),
 "lever":("Gorse Wake / deep olive pressure leaf",(.129,.184,.110),.548,.075,"leather"),
 "metal":("Gorse Wake / satin amber-bronze pin and nose",(.420,.231,.109),.429,.038,"brass"),
 "soft":("Gorse Wake / dark chestnut non-marring shoe",(.063,.041,.035),.807,.094,"welt"),
 "tab":("Gorse Wake / saddle leather keeper accents",(.275,.124,.053),.670,.155,"flap"),
}
def gg(g):
    v,f,uv=g
    return v+np.asarray((0.,0.,Z0)),f,uv
def closed_section_with_slant():
    # Elliptic profile broadens under the suitcase shell and visibly softens above.
    return [
        (-101.2,266.9),(-80.2,266.77),(-65.01,266.61),(-52.11,265.82),
        (-44.32,265.10),(-39.21,264.65),(-36.44,264.77),(-33.84,265.97),
        (-32.71,268.0),(-32.68,270.74),(-34.2,272.81),(-36.91,273.29),
        (-41.63,273.03),(-47.55,271.41),(-61.2,269.23),(-76.0,265.65),(-106.41,263.48),
        (-194.45,263.98),(-236.1,263.49),(-254.55,258.83),(-268.33,247.34),(-281.39,228.1),
        (-289.5,203.55),(-289.97,161.21),(-290.12,77.56),(-288.7,53.03),(-285.12,34.7),
        (-275.41,19.6),(-259.46,8.9),(-241.02,3.82),(-182.6,3.08),(-89.92,2.36),
        (0.,2.25),(106.7,2.47),(190.41,3.38),(239.03,3.64),(257.73,8.0),(274.61,18.08),
        (285.02,32.68),(289.32,52.69),(290.13,86.14),(290.12,159.5),(289.78,196.11),
        (284.70,223.18),(270.99,247.55),(253.72,258.70),(233.52,263.91),(181.3,263.82),
        (102.1,263.72),(68.5,264.15),(48.86,266.42),(36.21,269.18),(29.4,270.17),
        (22.17,270.54),(13.81,270.55),(8.07,270.59),(.32,271.21),(-8.6,273.51),
        (-18.3,276.30),(-31.16,277.45),(-47.24,276.47),(-67.15,273.67),(-92.96,272.55),
        (-112.50,273.42),(-125.47,272.43),(-134.41,273.61)]
def anchor():
    p=[(-29.86,2.72),(-29.51,3.69),(-28.54,4.16),(-25.69,3.39),(-25.17,2.95),
       (25.17,2.95),(25.69,3.39),(28.54,4.16),(29.51,3.69),(29.86,2.72)]
    return disc(p,(0.,-36.48,269.00),96,axis=0)
def base():
    # Central molded underside and the actual planar anvil / contact shelf.
    return gg(slab(0.,2.12,60.70,81.2,7.3,1.16,4.72,.63,.14))
def anvil():
    return gg(slab(0.,15.0,53.47,38.72,5.18,4.13,7.29,.47))
def inner_lines():
    p=[]
    for x in np.linspace(-22.8,22.8,14):
        p.append(gg(slab(x,13.51,.82,20.12,.36,6.92,7.39,.061))[:2])
    return G(*concat(p))
def outer_pad():
    return gg(slab(0.,-4.62,65.1,79.52,9.1,-.84,1.82,.81,.084))
def fixed_horn(s):
    points=[(s*29.18,-38.3,268.2,3.22,3.52),(s*29.36,-32.4,268.65,4.05,3.95),
        (s*29.96,-20.31,269.27,4.23,4.45),(s*29.57,-9.59,270.14,4.68,4.81),
        (s*29.22,-.19,270.78,4.93,5.13),(s*29.22,7.46,271.09,5.27,5.41),
        (s*29.12,15.2,270.71,5.26,5.08),(s*28.68,23.91,272.13,4.61,5.79),
        (s*27.87,31.51,268.88,3.61,4.18),(s*27.8,33.77,267.65,2.7,3.62)]
    # Horn is unbroken below the bore; no solid underneath the true open center.
    return tube(points,main=(1.,0.,0.),path_n=126,n=50)
def guard_ear(s):
    C=(s*30.28,PIV[1],PIV[2]);h=3.23
    return disc([(-h,6.55),(-h+.49,7.36),(h-.54,7.29),(h,6.68),(h,2.83),
        (h-.24,2.47),(-h+.23,2.47),(-h,2.79)],C,96,0,True)
def bar_pin():
    return disc([(-34.61,1.91),(-34.30,2.72),(-33.91,3.08),(-33.25,2.31),(-32.76,2.10),
       (32.76,2.10),(33.25,2.31),(33.91,3.08),(34.30,2.72),(34.61,1.91)],
       tuple(PIV),96,0)
def lever_axle():
    C=(0.,PIV[1],PIV[2])
    P=((-26.62,4.16),(-26.45,4.76),(-25.97,5.05),(25.97,5.05),(26.45,4.76),(26.62,4.16),
       (26.62,2.67),(26.39,2.38),(-26.39,2.38),(-26.62,2.67))
    return disc(P,C,96,0,True)
def lever_back():
    return gg(slab(0.,15.98,53.11,33.51,6.55,17.02,22.22,1.16,.44))
def lever_nose():
    return gg(slab(0.,14.04,49.32,19.10,3.08,10.55,18.86,.47,.13))
def teeth():
    p=[]
    for y,z in ((11.38,10.09),(14.18,10.10),(16.98,10.12),(19.78,10.16)):
        p.append(disc([(-23.63,.44,.29),(-23.31,.94,.58),(-22.4,1.08,.75),
            (22.4,1.08,.75),(23.31,.94,.58),(23.63,.44,.29)],(0.,y,Z0+z),62,0,False,.623)[:2])
    return G(*concat(p))
def touch_lines():
    p=[]
    for k,y in enumerate(np.linspace(16.4,26.2,6)):
        p.append(gg(slab(0.,y,37.2-1.1*k,.91,.42,21.45,23.0,.17,.12))[:2])
    return G(*concat(p))
def bartacks():
    p=[]
    for x in (-21.22,21.22):
        for y in (-92.1,-88.4,-84.7,-81.0,-77.3,-73.6,-69.9):
            p.append(tube([(x-.24,y-.98,267.16,.30,.26),(x,y,267.48,.38,.27),
                           (x+.25,y+.97,267.22,.30,.26)],main=(0.,0.,1.),path_n=14,n=14)[:2])
    for y in (-88.25,-75.41):
        for x in np.linspace(-20.3,20.3,17):
            p.append(tube([(x-.56,y,267.12,.22,.20),(x,y,267.37,.25,.27),(x+.55,y,267.13,.22,.20)],
                           main=(0.,0.,1.),path_n=10,n=12)[:2])
    return G(*concat(p))
def tip_bind():
    return gg(slab(0.,-131.77,49.38,6.83,1.81,10.63,13.19,.30,.055))
def keeper():
    # Closed section with a genuinely empty tunnel around the doubled webbing.
    return disc([(-6.0,26.09,6.91),(-5.81,26.59,7.22),(5.78,26.59,7.22),
       (6.,26.1,6.90),(5.93,25.81,6.65),(5.69,25.61,6.52),(-5.69,25.61,6.52),(-5.93,25.81,6.65)],
       (0.,-105.46,268.44),82,axis=1,loop=True,e=.305)

def design():
    def A(n,k,g):return n,k,g,None
    return [
       A("Full_circumference_woven_web_with_actual_threaded_tail","web",ribbon(closed_section_with_slant(),47.75,1.49,439)),
       A("Doubled_permanent_anchor_box_lockstitches","thread",bartacks()),
       A("Tail_sealed_leather_end_no_logo","tab",tip_bind()),
       A("Open_through_tail_organizer_ring","tab",keeper()),
       A("Protective_continuous_cocoa_backing","soft",outer_pad()),
       A("Molded_buckle_foot","frame",base()),
       A("Raised_real_strap_anvil","frame",anvil()),
       A("Fine_fixed_anvil_contact_ribs","soft",inner_lines()),
       A("Independent_fixed_anchor_return_rod","metal",anchor()),
       A("Left_continuous_wound_frame_shoulder","frame",fixed_horn(-1)),
       A("Right_continuous_wound_frame_shoulder","frame",fixed_horn(1)),
       A("Left_actual_captive_pin_bore","metal",guard_ear(-1)),
       A("Right_actual_captive_pin_bore","metal",guard_ear(1)),
       A("Fixed_cross_axis_pin_with_rolled_ends","metal",bar_pin()),
       A("Move_Actual_lever_sleeve","metal",lever_axle()),
       A("Move_Thumb_smooth_chamfered_cam_handle","lever",lever_back()),
       A("Move_Rounded_pressure_cam_nose","lever",lever_nose()),
       A("Move_Four_real_bronze_pressure_crests","metal",teeth()),
       A("Move_Thumb_grip_six_gentle_crowns","soft",touch_lines()),
       A("Olive_edge_heel_guard","soft",gg(slab(0.,30.7,61.7,10.88,3.52,1.43,4.82,.62))),
    ]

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
        base=c=np.asarray(c)
        z1=.92*np.exp(-((U-.125)/.042)**4)+.92*np.exp(-((U-.875)/.042)**4)
        z2=.92*np.exp(-((U-.193)/.017)**4)+.92*np.exp(-((U-.807)/.017)**4)
        c=base+z1[:,:,None]*np.array((.198,.117,.030))+z2[:,:,None]*np.array((.037,.111,.063))
    elif k=="brass":
        p.inputs["Metallic"].default_value=.81
        t+=.046*np.cos(TAU*(U*112.+V*4.))+.029*np.cos(TAU*(V*11.+U*7.))
    elif k=="paper":
        t-=.038*np.maximum(0.,f-1.18);t+=.051*np.cos(TAU*(U*73.+V*78.))*.35
    elif k=="linen":
        t+=.13*np.cos(TAU*(U*142.+V*117.))
    c=np.asarray(c);im=img(n+" / original packed color map",c*(1.+t[:,:,None]))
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
    u=a.uv_layers.new(name="Gorse Wake / directionally mapped original leather, textile and brass")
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
    a=bpy.data.objects.new("Eccentric_pressure_cam_real_pivot",None);s.collection.objects.link(a)
    a.location=tuple(PIV*M);a.empty_display_type="PLAIN_AXES";a.empty_display_size=.019
    pose(a,0.);return a
def pose(a,t):
    a.rotation_mode="XYZ";a.rotation_euler=(t,0.,0.)

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Digital threaded luggage loop, fixed anchor and real editable cam axis. Opening rotates about its X axis."
    a=axis(s);mats={k:woven(*q) for k,q in MATS.items()}
    for n,k,g,_ in design():
        o=obj(n,g,[mats[k]])
        if n.startswith("Move_"):
            o.parent=a;o.location=tuple(-PIV*M)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def section(A,h,k=0):return cut(A[1],float(h),k)
def turned(v,theta):
    a=np.cos(theta);b=np.sin(theta)
    R=np.array(((1.,0.,0.),(0.,a,-b),(0.,b,a)))
    return (v-PIV)@R.T+PIV
def position(A,theta):return turned(A[0],theta),turned(A[1],theta)
def pair(A,lbl):
    B=A[np.r_[True,np.diff(A)>.003]] if len(A) else A
    assert len(B)==2 and B[1]>B[0],(lbl,B)
    return B

def bearing(Q):
    P=Q["Fixed_cross_axis_pin_with_rolled_ends"];W=[]
    cam=Q["Move_Actual_lever_sleeve"]
    for k,s in (("Left",-1),("Right",1)):
        B=Q[f"{k}_actual_captive_pin_bore"];H=Q[f"{k}_continuous_wound_frame_shoulder"]
        for x in s*np.linspace(27.54,32.85,13):
            W+=gaps(section(B,x),section(P,x),PIV[1:],49,.328,.77,"real outer pin hole",(k,x))
            S0=section(H,x)
            if len(S0):
                line0=line(S0,PIV[1]-.157)
                if len(line0):assert max(line0)<PIV[2]-2.66,(k,x,line0)
    for x in np.linspace(-25.31,25.29,37):
        W+=gaps(section(cam,x),section(P,x),PIV[1:],63,.219,.59,"real open eccentric sleeve",x)
    return W
def pressure(Q):
    band=Q["Full_circumference_woven_web_with_actual_threaded_tail"]
    bridge=Q["Raised_real_strap_anvil"];C=Q["Move_Four_real_bronze_pressure_crests"]
    leaf=Q["Move_Rounded_pressure_cam_nose"];grip=Q["Move_Thumb_smooth_chamfered_cam_handle"]
    cp=[];gap=[];inter=[];raised=[];N=0
    # Measure where the real rounded crests, single return web and anvil
    # coincide, not the outer envelope of a solid extruded buckle.
    for x in np.linspace(-21.02,20.91,37):
        A=section(band,x);B=section(bridge,x);W=section(C,x)
        J=section(position(C,OPEN),x);K=section(position(leaf,OPEN),x)
        for y in (11.384,14.137,16.969,19.819):
            c=pair(line(W,y),("pressure tooth",x,y));b=pair(line(B,y),("anvil face",x,y))
            z=line(A,y);z=z[z>263.]
            assert len(z)==2,(x,y,z)
            q=c.min()-z.max();w=z.min()-b.max()
            assert -.035<q<.27 and .24<w<.70,("closed pull-through fit",x,y,c,b,z,q,w)
            cp.append(q);gap.append(w)
        for y in np.linspace(13.2,19.0,7):
            O=np.r_[line(J,y),line(K,y)]
            if len(O):
                S0=line(A,y);w=O.min()-S0.max()
                assert w>3.59,(x,y,w,O,S0)
                raised.append(float(w))
    for t in np.linspace(0.,OPEN,25):
        D=position(C,t)
        A=section(D,.719)
        # Use a fixed real window below the leading handle and above the true path.
        for y in np.linspace(9.74,24.72,27):
            o=line(A,y);z=line(section(band,.719),y)
            if len(o) and len(z):
                q=o.min()-z.max()
                assert q>-.055,("entire real cam sweep",float(t),y,q)
                inter.append(float(q))
        h=turned(grip[0],t).max(axis=0)[2]
        assert h>279.4
        N+=1
    assert len(cp)==148 and len(raised)>120 and len(inter)>270,(len(cp),len(raised),len(inter))
    return cp,gap,raised,inter,N,float(turned(grip[0],OPEN).max(axis=0)[2]-grip[0][:,2].max())
def loop_proof(Q):
    band=Q["Full_circumference_woven_web_with_actual_threaded_tail"]
    pin=Q["Independent_fixed_anchor_return_rod"]
    keeper0=Q["Open_through_tail_organizer_ring"]
    # Exercise the world-cross section through one continuous band, separated
    # hollow from the top layer at all fixture sites, not two unrelated strips.
    T=section(band,.327)
    aperture=[];clasp=[];rad=[];eye=[]
    for y in np.linspace(-222.13,226.85,75):
        a=line(T,y)
        lo=a[a<16.45];hi=a[a>262.05]
        assert len(lo)==2 and len(hi)>=2,(y,a)
        dz=min(hi)-max(lo)
        assert 257.0<dz<279.0,(y,dz,a)
        aperture.append(dz)
    for z in np.linspace(44.78,209.47,35):
        R=line(T[:,:,::-1],z)
        assert len(R)==4 and 573.65<R[2]-R[1]<580.20,(z,R)
        clasp.append(float(R[2]-R[1]))
    for x in np.linspace(-20.9,20.91,23):
        T0=section(band,x);A=section(pin,x)
        center=np.asarray((-36.48,269.))
        # Actual rod is enclosed by the returning fold for 121 degrees.
        for theta in np.linspace(-1.04,1.07,33):
            d=np.asarray((np.cos(theta),np.sin(theta)))
            r=radial(A,center,d)
            q=radial(T0,center,d)
            assert q is not None and r is not None and .05<q-r<2.0,(x,theta,q,r)
            rad.append(q-r)
    for y in np.linspace(-110.9,-100.1,17):
        K=section(keeper0,y,1);W=section(band,y,1)
        for x in np.linspace(-20.1,20.0,25):
            r=line(K,x)
            w=line(W,x)
            if len(r)==4:
                z=w[w>259.]
                assert len(z)>=4 and z.min()>r[1]+.06 and z.max()<r[2]-.06,(x,y,r,w)
                eye.append(float(min(z.min()-r[1],r[2]-z.max())))
    assert len(eye)>400 and min(eye)>.04,(len(eye),min(eye) if eye else None)
    lo=float(np.ptp(band[0][:,0]));assert 47.0<lo<50.4,lo
    return aperture,clasp,rad,eye,lo
def photo_case_fit(Q):
    band=Q["Full_circumference_woven_web_with_actual_threaded_tail"]
    returners=[];crown=[];floor0=[]
    caps=[]
    for top in (False,True):
        v,f,u=case_shell(top);caps.append(triangles(v,f))
    for x in (-21.35,-11.70,.519,11.63,21.58):
        T=section(band,x);heel=cut(caps[0],x,0);cap=cut(caps[1],x,0)
        for z in np.linspace(51.33,224.87,61):
            web=line(T[:,:,::-1],z)
            shell=np.r_[line(heel[:,:,::-1],z),line(cap[:,:,::-1],z)]
            if not len(shell):continue # the gap between the upper and lower trunks
            assert len(web)==4 and len(shell)>=2,(x,z,web,shell)
            clear=min(float(web[2]-max(shell)),float(min(shell)-web[1]))
            assert 2.10<clear<32.0,(x,z,clear)
            returners.append(clear)
        for y in np.linspace(-184.25,181.78,57):
            w=line(T,y);l=pair(line(heel,y),(x,y,"digital case bottom"));r=pair(line(cap,y),(x,y,"digital case top"))
            lo=l[0]-w[1];hi=min(w[w>260.])-r[1]
            assert .24<lo<1.95 and .18<hi<17.3,(x,y,lo,hi,w,l,r)
            crown.append(float(hi));floor0.append(float(lo))
    return dict(test_side_wall_clearances=len(returners),actual_case_floor_and_roof=len(floor0)+len(crown),
      side_minimum_mm=min(returners),base_minimum_mm=min(floor0),crown_minimum_mm=min(crown))

def native(a,parts):
    Q=next(o for o in parts if o.name.split(".")[0]=="Move_Thumb_smooth_chamfered_cam_handle")
    vs=list(Q.data.vertices)[::max(1,len(Q.data.vertices)//54)]
    def coords():return np.asarray([tuple(Q.matrix_world@p.co) for p in vs])*1000.
    first=coords();R=[]
    for t in (OPEN*.48,OPEN):
        pose(a,t);bpy.context.view_layer.update()
        q=coords();R.extend(np.linalg.norm(q-turned(first,t),axis=1).tolist())
    pose(a,0.);bpy.context.view_layer.update()
    assert len(R)>90 and max(R)<.016 and np.linalg.norm(coords()-first,axis=1).max()<.011,(len(R),max(R))
    return dict(evaluated_child_samples=len(R),max_error_mm=max(R))
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    E={n:k for n,k,g,_ in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(E)==20
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Eccentric_pressure_cam_real_pivot")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.005
    Q={};A={}
    for o in parts:
        n=o.name.split(".")[0];k=E[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        m=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert m==r==0 and vv>.05 and np.isfinite(v).all(),(n,m,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Move_"):assert o.parent==a,(n,o.parent)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles()
            T=v[np.asarray([tuple(t.vertices) for t in o.data.loop_triangles])]
        else:T=triangles(v,f)
        Q[n]=(v,T)
        A[n]=dict(material=k,vertices=len(v),faces=len(f),dims_mm=np.ptp(v,axis=0).tolist(),volume_mm3=vv,
                  non_two_incident_edges=m,reversed=r)
    assert set(Q)==set(E)
    bore=bearing(Q);p,an,opened,sweep,np0,end=pressure(Q);y,z,ar,eye,w=loop_proof(Q)
    raw=json.dumps(dict(asset=ASSET,format=mode,objects=A,mechanical_suitcase_loop=dict(
      size_mm=np.ptp(np.concatenate([a[0] for a in Q.values()]),axis=0).tolist(),actual_web_width_mm=w,
      true_world_axis_bore_sections=len(bore),bore_clearance_mm=[min(bore),max(bore)],
      longitudinal_closed_web_sandwich_probes=len(p),true_tooth_to_web_mm=[min(p),max(p)],
      anvil_to_web_clearance_mm=[min(an),max(an)],cam_tested_pose_count=np0,real_rotation_deg=math.degrees(OPEN),
      evaluated_cam_rising_mm=end,release_clearance_probes=len(opened),release_clearance_min_mm=min(opened),
      safe_digital_sweep_probe_count=len(sweep),blank_luggage_height_aperture_min_mm=min(y),
      blank_luggage_long_axis_aperture_min_mm=min(z),loop_fit_vertical_sites=len(y),loop_fit_across_sites=len(z),
      return_rod_outer_arc_sections=len(ar),short_tail_through_organizer_sections=len(eye),
      minimum_tail_organizer_clearance_mm=min(eye),transform_roundtrip=native(a,parts),photographic_suitcase_aperture=photo_case_fit(Q),
      scope="Digital mechanical fit and photography only; no physical load, installation or transport performance."),blender=bpy.app.version_string),
      indent=2,allow_nan=False)
    fp=out/f"audit-{mode}.json"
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


def case_shell(top):
    if top:
        P=((127.9,212.7,275.),(129.1,220.3,280.33),(132.1,224.27,284.91),(138.89,225.3,286.32),
           (195.04,225.01,286.52),(221.14,221.42,281.05),(240.54,212.81,271.15),(251.67,202.41,257.4),
           (258.71,190.2,237.6),(262.38,174.77,210.66))
    else:
        P=((4.48,181.0,213.87),(5.71,191.8,231.42),(12.76,202.01,250.17),(24.0,210.97,263.07),
           (41.21,219.8,278.4),(61.0,223.9,284.8),(95.,224.97,286.04),(123.71,225.02,286.16),
           (126.93,223.91,283.87),(128.1,219.17,281.04))
    return disc(P,(0.,0.,0.),150,axis=2,e=.234)
def suitcase(actors):
    m={
      "body":woven("Photo only / grey eucalyptus hard shell",(.066,.126,.105),.646,.071,"welt"),
      "edge":woven("Photo only / charcoal cocoa travel seam",(.037,.055,.047),.743,.121,"welt"),
      "metal":woven("Photo only / matte muted strap-context hardware",(.091,.089,.074),.666,.083,"bronze")}
    def put(n,k,g):actors.append(obj("Photo only / "+n,g,[m[k]]))
    put("upper blank suitcase shell","body",case_shell(True));put("lower blank suitcase shell","body",case_shell(False))
    for q,h,w in ((0,125.51,2.9),(1,130.77,2.0)):
        P=((h-w,222.79,283.74),(h-w*.4,224.62,285.69),(h+w*.53,224.82,285.84),(h+w,223.32,284.15))
        put("real split seam rib "+str(q),"edge",disc(P,(0.,0.,0.),152,axis=2,e=.232))
    for s in (-1,1):
        for y in (-237.,236.):
            p0=[(s*(-x),r) for x,r in ((-.17,19.88),(.17,21.61),(6.68,23.31),(13.66,23.15),(17.58,21.23),(18.3,18.08))]
            put("visible soft travel wheel cradle "+str((s,y)),"edge",disc(p0,(s*222.,y,26.2),82,axis=0))
    P=((216.1,-86.21,144.18,7.99,10.11),(227.31,-71.42,151.44,8.22,10.63),
       (235.54,-46.22,156.18,10.3,11.23),(236.42,-9.78,158.28,11.22,11.82),
       (235.53,42.89,156.21,10.21,11.03),(228.57,68.21,152.13,8.43,10.08),(215.8,85.81,144.95,7.83,9.07))
    put("generic molded carry handle on photographed suitcase","edge",tube(P,main=(1.,0.,0.),path_n=143,n=60))
    for x in (-147.,-73.,74.,146.):
        for l,s in ((248.9,.85),(253.1,1.0)):
            p2=slab(x,0.,6.89*s,301.43*s,2.19, l,l+12.04,.65,.45)
            p2[0][:,2][:] -= (p2[0][:,1]**2)*.000075 + .00025*x*x
            put("low molded shell rib "+str((x,l)),"body",p2)

def render(out,mode,view,size,samples):
    path=out/f"{mode}-{view}-{size}.png"
    if path.exists():raise FileExistsError(path)
    s=load(out,mode);assets=[o for o in s.objects if o.type=="MESH"];actors=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Eccentric_pressure_cam_real_pivot")
    if view=="use":suitcase(actors)
    if view=="opened":pose(a,OPEN)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=8.0,location=(0.,0.,.00086))
    m=bpy.data.materials.new("Photo only / warm coal cotton stage");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.039,.030,.034,1.);p.inputs["Roughness"].default_value=.887
    aa=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");cc=n.new("ShaderNodeTexCoord")
    aa.inputs["Scale"].default_value=582.;b.inputs["Strength"].default_value=.204;b.inputs["Distance"].default_value=.000183
    l.new(cc.outputs["Object"],aa.inputs["Vector"]);l.new(aa.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
        ("Saffron linen moody key",(-.648,-.443,.765),149.,.418,.585,(1.,.924,.841)),
        ("Copper return edge",(.442,.483,.577),109.,.322,.575,(1.,.861,.749)),
        ("Cool coat paper fill",(.414,-.339,.618),38.,.339,.419,(.881,.937,1.)),
        ("Muted road reflection",(-.448,.494,.346),38.7,.291,.319,(1.,.864,.744))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=where;aim(o,(0.,-.016,.222))
    w=bpy.data.worlds.new("Photo only / faint dark grey fill");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.383,.328,.305,1.)
    p.inputs["Strength"].default_value=.113
    d=bpy.data.cameras.new("Gorse Wake / web and cam views");d.type="ORTHO";d.clip_start=.001;d.clip_end=9.
    o=bpy.data.objects.new("Gorse Wake / orthographic camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.679,-.608,.509);aim(o,(0.,.008,.148));framed(o,assets,aspect)
    elif view=="use":
        o.location=(.804,.551,.613);aim(o,(0.,.009,.138));framed(o,assets+actors,aspect)
    elif view=="path":
        o.location=(.851,.088,.447);aim(o,(0.,0.,.139));framed(o,assets,aspect)
    elif view=="opened":
        o.location=(.272,.059,.430);aim(o,(0.,.008,.277));d.ortho_scale=.155
    elif view=="anchor":
        o.location=(-.167,-.154,.381);aim(o,(.002,-.046,.271));d.ortho_scale=.146
    else:
        o.location=(.149,-.119,.460);aim(o,(.002,.002,.274));d.ortho_scale=.136
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.51
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",path,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","opened","path","anchor"),nargs="?")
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
