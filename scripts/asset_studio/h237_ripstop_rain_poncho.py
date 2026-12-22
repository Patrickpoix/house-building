"""H237 Reed: original coated-ripstop hooded rain poncho, garment-only display.
Construction references only; no vendor pattern, wording, mesh or logo:
https://seatosummit.com/products/ultra-sil-nano-poncho
https://www.decathlon.com/products/simond-mt500-60l-hiking-rain-poncho-324443
A broad taped cape, real arm exits and lower drape, a faced rain hood with a
formed visor, and four matching side press-studs in the fixed dressed pose.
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

ASSET="H237";STEM="h237-reed-coated-ripstop-rain-poncho";M=.001;TAU=math.tau
R0=.329
SNAPS=(.782,.876)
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

def thick(v,f,wall):
    v=np.asarray(v,float)
    ids=sorted(set(j for q in f for j in q));lookup={j:i for i,j in enumerate(ids)}
    v=v[ids];f=[tuple(lookup[j] for j in q) for q in f]
    n=len(v);d=np.zeros_like(v);seen={}
    # Angle/area weighted normals are continuous through the saddle; keep only
    # the three physical apertures as uncapped fabric boundaries.
    for length in (3,4):
        a=np.asarray([p for p in f if len(p)==length])
        if not len(a):continue
        q=v[a];N=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        if length==4:N+=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,0])
        np.add.at(d,a.ravel(),np.repeat(unit(N),length,axis=0))
    for q in f:
        for a,b in zip(q,q[1:]+q[:1]):
            k=tuple(sorted((a,b)))
            if k in seen:
                assert seen[k]==(b,a),(a,b,"surface winding")
                del seen[k]
            else:seen[k]=(a,b)
    W=wall if np.isscalar(wall) else np.asarray(wall)[ids,None]
    push=v-W*unit(d)
    q=f+[tuple(n+i for i in p[::-1]) for p in f]
    q.extend((b,a,a+n,b+n) for a,b in seen.values())
    return data(np.concatenate((v,push)),q)

def cord(path,r,closed=False,N=9):
    p=np.asarray(path);n=len(p)
    d=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    if not closed:d[0]=unit(p[1]-p[0]);d[-1]=unit(p[-1]-p[-2])
    cross=unit(np.cross(d,(0.,1.,0.)))
    fallback=np.linalg.norm(cross,axis=-1)<.20
    cross[fallback]=unit(np.cross(d[fallback],(0.,0.,1.)))
    C=unit(np.cross(d,cross))
    a=np.arange(N)*TAU/N
    Q=p[:,None,:]+r*(cross[:,None,:]*np.cos(a)[None,:,None]+C[:,None,:]*np.sin(a)[None,:,None])
    v=Q.reshape(-1,3);f=[]
    for j in range(n if closed else n-1):f.extend(rows(j*N,((j+1)%n)*N,N))
    if not closed:f.extend((tuple(range(N)),tuple(range(n*N-1,(n-1)*N-1,-1))))
    return data(v,f)



def rows(a,b,n):return [(a+i,b+i,b+(i+1)%n,a+(i+1)%n) for i in range(n)]

def neck(a):
    return stack(78.7*np.sin(a)+1.35,4.82-62.8*np.cos(a),
                 1034.31-7.31*np.cos(a)+1.15*np.cos(2.0*a))

def opening(t):
    return S((t-R0)/.16)*(5.8+48.5*S((t-.352)/.174)*(1.-S((t-.674)/.142))+13.9*S((t-.887)/.104))

def cloak(a,t,branch):
    a,t=np.broadcast_arrays(a,t)
    ca=np.cos(a);si=np.sin(a)
    d=S(t/.175)
    X=(78.7+638.1*(.49*t+.51*t**.76))*si+1.35
    Y=(4.82-(62.8+220.*t+44.5*t*np.maximum(-ca,0.))*ca)
    Y+=(12.1*t**2)*np.sin(a*2.0+.36)
    # Different fabric lengths side-to-front and front-to-rear, with
    # slow evolving, nonlinear rain-shell puckers.
    H=438.8+221.5*ca**2+81.6*np.maximum(-ca,0.)**2
    hz=(.142*t+.858*t**1.57)
    fold=d**2*(11.6*np.sin(7.0*a+2.7*t)+7.57*np.cos(11.*a-3.3*t)+4.33*np.sin(17.*a+.5)*t)
    fold+=t**1.4*(5.9*np.sin(3.0*a-.5)+2.75*np.cos(13*a-.719))
    X+=d*(2.91*np.sin(4*a+2.0*t)+6.31*t*np.sin(9*a-.53)*si)
    Y+=d**1.6*(4.1*np.cos(7*a+2.7*t)+6.2*t*np.sin(11*a-1.7*t))
    Y-=branch*opening(t)*np.exp(-(ca/.392)**2)
    Z=neck(a)[...,2]-H*hz+fold
    Z+=14.2*t**2*np.sin(2*a+.68)
    return stack(X,Y,Z)

def cape():
    n=164
    a0=np.linspace(-math.pi/2,math.pi/2,n);a1=a0+math.pi
    t=np.unique(np.r_[np.linspace(0.,1.,134),R0,.782,.876])
    F0=cloak(a0[None,:],t[:,None],1);B0=cloak(a1[None,:],t[:,None],-1)
    V=np.concatenate((F0.reshape((-1,3)),B0.reshape((-1,3))))
    s=len(t)*n;I=np.arange(s*2).reshape((2,len(t),n))
    # Shoulder edges are topologically shared above both genuine arm exits.
    I[1,t<=R0,0]=I[0,t<=R0,-1];I[1,t<=R0,-1]=I[0,t<=R0,0]
    f=[]
    for q in I:
        for j in range(len(t)-1):
            f.extend((q[j,i],q[j+1,i],q[j+1,i+1],q[j,i+1])for i in range(n-1))
    J=np.asarray(V)
    w=1.03+.13*np.sin(.013*J[:,2]+.4);w=np.clip(w,.95,1.16)
    return thick(V,f,w)

def face(a):
    c=np.cos(a);s=np.sin(a)
    return stack(108.1*s*(1.-.078*c)+1.5,
                 -119.4-13.4*c+5.82*np.cos(2.*a+.16),
                 1193.81-132.2*c+3.5*np.cos(2.0*a)+2.18*s)

def hood(a,t):
    a,t=np.broadcast_arrays(a,t)
    N=neck(a);F=face(a)
    c=np.cos(a);si=np.sin(a);heel=np.maximum(-c,0.)
    W=1.-np.maximum(c,0.)**.85
    P=N+stack((19.8+31.7*W)*si,-26.3+112.6*heel,34.4+126.6*W)
    Q=F+stack((10.7+24.3*W)*si,31.1+65.9*heel,4.2+46.7*heel)
    J=((1.-t)**3)[...,None]*N+3.*(t*(1.-t)**2)[...,None]*P+3.*((1.-t)*t*t)[...,None]*Q+(t**3)[...,None]*F
    z=.91*np.sin(7*a+3*t)+.34*np.cos(12*a-6*t)
    J[...,2]+=z*np.sin(math.pi*t)**2
    J[...,1]+=1.10*np.sin(4*a-.4+4*t)*np.sin(math.pi*t)**2
    return J

def hood_shell():
    a=(np.arange(196)*TAU/196)
    t=np.linspace(0.,1.,88)
    J=hood(a[None,:],t[:,None])
    n=len(a)
    f=[p[::-1] for j in range(len(t)-1) for p in rows(j*n,(j+1)*n,n)]
    return thick(J.reshape(-1,3),f,1.27)

def peak():
    a=np.linspace(math.pi-1.063,math.pi+1.063,134)
    t=np.linspace(0.,1.,24)
    A,T=np.meshgrid(a,t)
    P=face(A)
    power=np.clip(np.cos((A-math.pi)*1.47),0.,1.)**1.1
    P[...,0]+=4.52*np.sin(A)*T
    P[...,1]+=6.81-42.70*T*power-2.8*T
    P[...,2]+=.27-6.18*T**1.81+5.81*T*(1.-power)
    n=len(a)
    f=[(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1) for j in range(len(t)-1) for i in range(n-1)]
    return thick(P.reshape((-1,3)),f,1.76),P[-1]

def anchors(s,t):
    a=math.pi/2 if s>0 else -math.pi/2
    A=cloak(a,t,1);B=cloak(a,t,-1)
    C=.5*(A+B)+np.array((s*3.45,0.,0.))
    return A,B,C

def tab(s,t,isfront):
    F,B,C=anchors(s,t)
    # Broad bonded overlap tabs bridge the two (intentionally separate) side
    # leaves. The two outer laminate planes stay parallel at the hardware.
    y0,y1=(F[1]-11.8,C[1]+10.0) if isfront else (C[1]-9.5,B[1]+10.6)
    L=np.linspace(y0,y1,37);w=np.linspace(-1.,1.,23);Y,U=np.meshgrid(L,w)
    f0=(Y-y0)/(y1-y0)
    k0=1.-.19*(abs(f0-.5)*2.)**7
    Z=C[2]+14.8*U*k0+.81*np.sin(TAU*f0)
    f1=S((abs(Y-C[1])-6.0)/10.5)
    X=C[0]+s*((-1.72 if isfront else 1.34)-3.24*f1)
    P=stack(X,Y,Z)
    m=len(L)
    f=[(j*m+i,(j+1)*m+i,(j+1)*m+i+1,j*m+i+1)for j in range(len(w)-1)for i in range(m-1)]
    if s<0:f=[q[::-1]for q in f]
    return thick(P.reshape(-1,3),f,1.31)

def snap_lathe(profile,s,C,inside=False,n=112):
    a=(np.arange(n)+.227)*TAU/n
    V=[];F=[]
    for k,r in profile:V.extend(stack(np.full(n,C[0]+s*k),C[1]+r*np.cos(a),C[2]+r*np.sin(a)).tolist())
    for j in range(len(profile) if inside else len(profile)-1):F.extend(rows(j*n,((j+1)%len(profile))*n,n))
    if not inside:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-n-1,-1))))
    return data(V,F)

MALE=((-3.82,4.60),(-3.72,5.34),(-3.41,5.78),(-2.60,5.88),(-2.29,5.52),(-2.09,4.31),
      (-1.97,2.44),(-1.33,2.37),(-.51,2.55),(.42,2.63),(1.10,2.58),(1.57,2.44),(1.72,2.21))
FEMALE=((-0.82,3.17),(-.61,2.93),(-.30,2.88),(.51,2.86),(1.36,2.89),(2.19,2.91),(2.99,3.05),
        (3.46,3.53),(3.66,5.42),(3.41,6.33),(3.06,6.70),(2.57,6.83),(1.34,6.84),(.52,6.61),
        (-.37,5.82),(-.65,4.31))

def draw_guides():
    rings=[];leads=[]
    a=(np.arange(69)+.212)*TAU/69
    for s in (-1,1):
        P=face(s*.481)+np.array((s*.40,-.16,-4.9))
        # Hollow stitched surface-guides, not a solid decorative dot. The
        # cord follows the central normal through the flange before drooping.
        profile=((-2.86,2.08),(-2.40,1.86),(1.98,1.84),(2.86,2.13),(2.86,3.392),
                 (2.37,3.80),(1.42,3.75),(-1.94,3.82),(-2.79,3.45))
        V=np.concatenate([stack(P[0]+r*np.cos(a),np.full_like(a,P[1]+k),P[2]+r*np.sin(a)) for k,r in profile])
        q=len(a);F=[p for i in range(len(profile)) for p in rows(i*q,((i+1)%len(profile))*q,q)]
        rings.append(data(V,F))
        # Sample a relaxed taut-to-droop path without passing through the rim.
        u=np.array((0.,.15,.28,.42,.58,.73,.85,1.));p=np.array([(.14*s,8.33,0.),(.06*s,4.31,.03),
            (0.,-.12,-.06),(0.,-4.11,-.12),(-.20*s,-10.07,-2.01),(-1.01*s,-15.81,-12.70),
            (-3.71*s,-17.08,-30.04),(-4.93*s,-16.74,-46.45)])
        z=np.linspace(0.,1.,77);X=stack(*(cubic(z,u,p[:,i])for i in range(3)))+P
        leads.append(cord(X,1.20,N=11))
        end=X[-1];a0=X[-8];C=end+(end-a0)*.33
        leads.append(cord(np.stack((a0,end,C)),1.59,N=11))
    return concat(rings),concat(leads)

def design():
    m=[];f=[];t=[];seams=[]
    for s in (-1,1):
        for d in SNAPS:
            F,B,C=anchors(s,d)
            t.extend((tab(s,d,True),tab(s,d,False)))
            m.append(snap_lathe(MALE,s,C))
            f.append(snap_lathe(FEMALE,s,C,True))
        for branch in (-1,1):
            a0=s*math.pi/2.
            d=np.linspace(R0+.008,1.0,114)
            P=cloak(np.full_like(d,a0),d,branch)+np.array((-.29*s,0.,.29))
            seams.append(cord(P,1.52,N=9))
        d=np.linspace(.054,R0-.008,42)
        P=cloak(np.full_like(d,s*math.pi/2),d,1)+np.array((0.,0.,.465))
        seams.append(cord(P,1.03,N=8))
    for p,q in ((-math.pi/2,math.pi/2),(math.pi/2,1.5*math.pi)):
        a=np.linspace(p,q,203)
        P=cloak(a,np.full_like(a,.994),1 if p<0 else -1)
        seams.append(cord(P,1.79,N=9))
    a=np.linspace(0.,TAU,236,endpoint=False)
    seams.extend((cord(neck(a)+np.array((0.,0.,.16)),1.72,True,N=10),cord(face(a),1.98,True,N=10)))
    brim,edge=peak()
    seams.append(cord(edge+np.array((0.,0.,.57)),1.03,N=8))
    rings,laces=draw_guides()
    D=[("01 / Two loose coated panels with real side arm exits","cape",cape()),
       ("02 / Hollow lined rain hood and true face passage","hood",hood_shell()),
       ("03 / Formed rain visor with uplifted surface crown","brim",brim),
       ("04 / Welded overlap tabs for all four press studs","hood",concat(t)),
       ("05 / Four rounded male retention plugs","metal",concat(m)),
       ("06 / Four full female sockets in the fixed snap pose","metal",concat(f)),
       ("07 / Taped neck, bound arms, hood and rain hems","seam",concat(seams)),
       ("08 / Two true holed external cord guides","metal",rings),
       ("09 / Two threaded hood drawcord ends with molded stops","cord",laces)]
    return D

MATS={
 "cape":("01 Warm mineral chestnut coated mini-ripstop",(.297,.127,.066),.65,.11),
 "hood":("02 Roasted cider lined hood and side reinforcement",(.239,.087,.046),.68,.12),
 "brim":("03 Toasted pecan contrast rain visor",(.187,.070,.040),.67,.10),
 "metal":("04 Rounded dark aged brass press studs",(.183,.120,.078),.38,.0),
 "seam":("05 Umber seam tape and edge binding",(.138,.065,.036),.76,.10),
 "cord":("06 Woven muted amber hood cord",(.355,.181,.086),.81,.17),
}
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def ripstop(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if k=="metal":
        p.inputs["Metallic"].default_value=.81
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    u=(U*48)%1.;v=(V*48)%1.
    ru=np.minimum(u,1.-u);rv=np.minimum(v,1.-v)
    locks=.117*(np.exp(-(ru/.049)**2)+np.exp(-(rv/.049)**2))
    yarn=.039*np.cos(TAU*(U*173+.089*np.sin(TAU*V*16)))+.030*np.sin(TAU*(V*171+.095*np.cos(TAU*U*17)))
    grit=np.random.default_rng(237+len(k)).normal(0.,.019,size=U.shape)
    ff=locks+yarn+grit+.013*np.sin(TAU*(U*8.+V*5.))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    img0=d.new("ShaderNodeTexImage");img0.image=img(n+" / original fine coated ripstop cross-grid",color)
    l.new(img0.outputs["Color"],p.inputs["Base Color"])
    b=d.new("ShaderNodeBump");b.inputs["Strength"].default_value=.178;b.inputs["Distance"].default_value=.000141
    f=d.new("ShaderNodeTexNoise");f.inputs["Scale"].default_value=3118.;f.inputs["Detail"].default_value=2.5
    tv=d.new("ShaderNodeTexCoord");l.new(tv.outputs["Object"],f.inputs["Vector"])
    l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,indices=None):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for p in materials:a.materials.append(p)
    if indices is not None:a.polygons.foreach_set("material_index",indices)
    u=a.uv_layers.new(name="Portable coated ripstop direction")
    az=(np.arctan2(v[:,0]-1.1,-v[:,1])+math.pi)/TAU
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    uv=stack(az[ids].copy(),v[ids,2]/325.)
    for p in a.polygons:
        I=slice(p.loop_start,p.loop_start+p.loop_total)
        if np.ptp(uv[I,0])>.5:uv[I,0]+=uv[I,0]<.5
    uv[:,0]*=9.15
    u.data.foreach_set("uv",np.ascontiguousarray(uv,dtype=np.float32).ravel())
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Draped cloth rain poncho with brim hood and snapped side tabs; no mannequin or inscriptions."
    mats={k:ripstop(*p,k) for k,p in MATS.items()}
    for n,k,g in design():
        o=obj(n,g,[mats[k]])
        if n.startswith("01"):o["construction"]="Controlled ventilation: real arm exits and loose hem; coated-material appearance only, no performance certification."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H237 BUILD COMPLETE",out,flush=True)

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


def component_count(v,F):
    V={};ids=[]
    for a in v:
        k=tuple(np.round(a,4))
        if k not in V:V[k]=len(V)
        ids.append(V[k])
    P=list(range(len(V)))
    def root(x):
        while P[x]!=x:
            P[x]=P[P[x]];x=P[x]
        return x
    for f in F:
        i=root(ids[f[0]])
        for x in f[1:]:
            j=root(ids[x])
            if i!=j:P[j]=i
    return len({root(i) for i in range(len(P))})


def audit(out,mode):
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(s.objects)==9
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.materials)==1 and o.data.uv_layers
        k=o.name[:2];e=topology(v,f);V=vol(v,f)
        assert e==0 and V>0.,(k,e,V)
        if k in ("01","02","05","06","08"):
            c=component_count(v,f)
            assert c==({"01":1,"02":1,"05":4,"06":4,"08":2}[k]),(k,c)
        if k=="01":assert 1600000.<V<1750000.,V
        Q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==9
    def hits(k,p,d,m):
        p=np.asarray(p);d=np.asarray(d);t=0.;R=[]
        while t<m and len(R)<8:
            _,_,_,h=Q[k][1].ray_cast(tuple(p+t*d),tuple(d),m-t)
            if h is None:break
            R.append(t+h);t+=h+.018
        return np.asarray(R)
    for x in (-42.68,3.51,46.91):
        for z in (1129.72,1176.31,1220.71,1261.84):
            for k in ("02","03","07","08","09"):
                h=hits(k,(x,-231.,z),(0.,1.,0.),164.)
                assert not len(h),(x,z,k,h,"true unobstructed face aperture")
    for x in (-40.25,.77,40.47):
        for y in (-28.93,2.81,27.16):
            for k in ("01","02","07"):
                assert not len(hits(k,(x,y,286.16),(0.,0.,1.),787.4)),(x,y,k,"head passage from completely open hem")
    Arm=[]
    for side in (-1,1):
        for t in (.437,.489,.531,.584,.628):
            F,B,C=anchors(side,t);p=C+np.array((side*91.13,0.,0.))
            for y in (-11.0,1.28,10.63):
                for z in (-5.33,3.55):
                    for k in ("01","04","07"):
                        h=hits(k,p+np.array((0.,y,z)),(-side,0.,0.),216.4)
                        assert not len(h),(side,t,y,z,k,h,"real lateral arm passage")
            Arm.append(float(abs(F[1]-B[1])))
    sn=[]
    for side in (-1,1):
        for t in SNAPS:
            F,B,C=anchors(side,t);p=C+np.array((side*12.7,0.,0.))
            H=hits("05",p,(-side,0.,0.),22.6);K=hits("06",p,(-side,0.,0.),22.6)
            assert len(H)==2 and 10.87<H[0]<11.12 and not len(K),(side,t,H,K,"seated male peg and true female bore")
            for x in (-.337,.417,1.312):
                for a in (.319,2.811,5.479):
                    p=C+np.array((side*x,0.,0.));d=(0.,np.cos(a),np.sin(a))
                    R=hits("05",p,d,11.);Q0=hits("06",p,d,11.)
                    assert len(R)==1 and len(Q0)==2 and .199<Q0[0]-R[0]<.537,(side,t,x,a,R,Q0)
                    sn.append(float(Q0[0]-R[0]))
            p=C+np.array((side*13.,.397,.209))
            H=hits("04",p,(-side,0.,0.),27.)
            assert len(H)==4 and 1.03<H[1]-H[0]<1.56 and 1.03<H[3]-H[2]<1.56,(side,t,H,"real folded tabs mounted under snap")
    guide=[]
    for side in (-1,1):
        P=face(side*.481)+np.array((side*.40,-.16,-4.9))
        assert not len(hits("08",P+(0.,-9.,0.),(0.,1.,0.),18.))
        h=hits("09",P+(8.,0.,0.),(-1.,0.,0.),15.)
        assert len(h)==2 and 2.24<h[1]-h[0]<2.47,(side,h)
        for a in (.261,2.143,4.31):
            d=(math.cos(a),0.,math.sin(a))
            a0=hits("09",P,d,7.);b=hits("08",P,d,7.)
            assert len(a0)==1 and len(b)==2 and .48<b[0]-a0[0]<.76,(side,d,a0,b)
            guide.append(float(b[0]-a0[0]))
    peakW=[]
    for x in (-53.16,-22.81,1.41,28.91,52.06):
        for y in (-128.71,-115.23):
            H=hits("03",(x,y,1421.78),(0.,0.,-1.),150.0)
            assert len(H)==2 and 1.62<H[1]-H[0]<2.32,(x,y,H,"formed rain visor")
            peakW.append(float(H[1]-H[0]))
    v=Q["02"][0]
    h=v[(v[:,2]>1287.)&(abs(v[:,0])<48.)][:,1].min()
    vis=float(h-Q["03"][0][:,1].min())
    assert 29.0<vis<46.8,vis
    dim=np.ptp(np.concatenate([o[0] for o in Q.values()]),axis=0)
    assert 1424.<dim[0]<1448. and 615.<dim[1]<647. and 1016.<dim[2]<1044.,dim
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=9,
           draped_dims_mm=dim.tolist(),true_face_aperture_path_gauges=12,
           unobstructed_hem_to_head_path_gauges=9,open_arm_passage_gauges=60,
           loose_side_gap_design_mm=[min(Arm),max(Arm)],physically_mated_snap_count=4,
           loaded_snap_radial_clearance_mm=[min(sn),max(sn)],true_threaded_hood_guides=2,
           cord_guide_radial_clearance_mm=[min(guide),max(guide)],
           loaded_rain_visor_projection_mm=vis,formed_visor_normal_thickness_mm=[min(peakW),max(peakW)],
           note="One hooded rain poncho, fixed snapped pose. Water shedding represented by geometry and materials; not certified for protection.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H237 AUDIT PASS",raw,flush=True)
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
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.014-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark burnt stone entryway stage")
    stage.diffuse_color=(.027,.023,.023,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed coated ripstop",(-1.136,-1.261,1.483),109.,.427,1.301,(1.,.934,.866)),
        ("Fine rear rim",(.939,.834,1.424),69.7,.271,1.168,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.574,-1.068,.712),23.1,.401,.359,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.014,.656))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed coated ripstop studio record")
    o=bpy.data.objects.new("Washed coated ripstop studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="snap":
        C=anchors(1,SNAPS[0])[2]*M;C[2]+=.014-z
        o.location=Vector(tuple(C+(.347,-.161,.096)));aim(o,C);d.ortho_scale=.236
    elif view=="side":
        o.location=(2.871,-.493,1.263);aim(o,(0.,.003,.651));framed(o,parts,size)
    elif view=="hero":
        o.location=(.477,-2.552,1.564);aim(o,(0.,-.010,.653));framed(o,parts,size)
    elif view=="back":
        o.location=(-.570,2.637,1.425);aim(o,(0.,.013,.621));framed(o,parts,size)
    else:
        o.location=(.290,-1.366,1.484);aim(o,(.014,-.014,1.158+.014-z));d.ortho_scale=.563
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
    print("H237 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","side","snap"),nargs="?")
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
