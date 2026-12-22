"""H242 Ember Mile: original two-pose trouser-cuff retaining bands for cyclists.
Functional references only:
https://de.ortlieb.com/en/products/reflective-strap
https://www.brooksengland.com/products/accessories-trouser-strap-black-BTR1000A17202
A soft burnt-umber wrap with smoked silver facing, split road-light panel and
real hook/loop geometry. One band is wrapped, one laid open. The silver material
is a visual interpretation only, not an optical specification or safety rating.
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

ASSET="H242";STEM="h242-ember-mile-cycling-trouser-bands";M=.001;TAU=math.tau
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

PER=296.10;LEN=354.8;HOOP_R=47.02;RADIAL_STEP=3.87
OPEN_Y=-58.0;CLOSED=np.array((-62.,44.,0.));PHI=-.18
HOOK=(303.8,351.6);LOOP=(5.8,61.7)
TAPER=((66.4,176.4),(182.6,281.4))
NMODE={0:"Open",1:"Wrapped"}

def local_radius(s):
    s=np.asarray(s)
    a=s*TAU/PER+PHI
    return HOOP_R+2.91*np.cos(2.*a-.29)+.46*np.sin(a+.33)+RADIAL_STEP*S((s-PER+9.2)/10.4)

def span(s):
    return cubic(s,[-.3,0.,.55,1.5,2.6,4.1,6.,10.,18.,62.,100.,264.,329.,344.5,349.7,353.,354.4,LEN],
       [11.8,11.8,13.7,15.3,17.1,18.29,19.18,20.19,20.5,20.15,19.86,19.90,20.22,19.88,19.03,16.63,13.88,12.01])
def tick(p,s):
    s=np.asarray(s)
    if p:
        a=TAU*s/PER+PHI;r=local_radius(s)
        z=21.07+.79*np.sin(a-.4)+.51*np.sin(2.*a+.55)
        N=stack(np.cos(a),np.sin(a),0.)
        B=stack(0.*a,0.*a,0.*a+1.)
        C=CLOSED+stack(r*np.cos(a),r*np.sin(a),z)
    else:
        x=s-.5*LEN;f=s/108.
        y=OPEN_Y+9.47*np.cos(f+.449)+4.22*np.sin(s/66.5)+.022*(s-180.)
        z=4.88+.83*np.cos(s/62.)+1.64*S((s-308.)/51.)+.64*np.cos(s/34.3)
        slope=-9.47/108.*np.sin(f+.449)+4.22/66.5*np.cos(s/66.5)+.022
        A=unit(stack(-slope,np.ones(slope.shape),0.))
        Twist=.109*np.sin((s-14.)/68.)+.142*S((s-319.)/36.)
        B=A*np.cos(Twist[...,None])+stack(0.,0.,np.sin(Twist))
        N=stack(0.,0.,np.cos(Twist))-A*np.sin(Twist[...,None])
        C=stack(x,y,z)
    return C,B,N

def warp(p,s,u,h):
    s,u,h=np.broadcast_arrays(s,u,h)
    C,B,N=tick(p,s)
    return C+B*u[...,None]+N*h[...,None]
def uv(s,u):
    return stack(np.asarray(s)/85.,np.asarray(u)/37.+.5)

def tube(s,a,V,mi=None):
    n=len(a);v=np.asarray(V).reshape((-1,3));f=[]
    for j in range(len(s)-1):f+=rows(j*n,(j+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return data(v,f)

def ground(p):
    s=np.unique(np.r_[np.linspace(0.,LEN,321),[.55,1.50,2.6,4.1,6.,10.,349.7,353.,354.4]])
    a=TAU*np.arange(40)/40.;c=np.cos(a);d=np.sin(a)
    W=span(s[:,None]);X=(W*np.sign(c)*abs(c)**.64)
    relief=(1.02+.051*np.cos(s[:,None]/12.70)+.042*np.sin(X/2.01))*np.sign(d)*abs(d)**.49
    V=warp(p,s[:,None],X,relief)
    v,f=tube(s,a,V)
    U=uv(np.broadcast_to(s[:,None],X.shape),X).reshape(-1,2)
    mirow=[int(abs(c[k]+c[(k+1)%len(a)])*.5>.957) for k in range(len(a))]
    return (v,f,U),mirow*(len(s)-1)+[1,1]

def panel(p,lo,hi,w,mid,wall,n=80):
    s=np.linspace(lo,hi,n);a=TAU*np.arange(28)/28.;ca=np.cos(a);sa=np.sin(a)
    C=.61+.39*np.maximum(.0,(1.-(2.*(s-lo)/(hi-lo)-1.)**14))**.52
    x=w*C[:,None]*np.sign(ca)*abs(ca)**.61
    h=mid+wall*np.sign(sa)*abs(sa)**.55
    V=warp(p,s[:,None],x,h)
    v,f=tube(s,a,V)
    Q=uv(np.broadcast_to(s[:,None],x.shape),x).reshape(-1,2)
    return v,f,Q
def join(G):
    A=concat([(v,f) for v,f,_ in G])
    return (*A,np.vstack([u for _,_,u in G]))

def sewn(p):
    D=[]
    for side in (-1,1):
        for a in np.arange(9.,346.1,3.86):
            s=a+np.linspace(-.96,.96,8);X=side*(span(s)-1.55)
            h=.60+.11*np.sin(np.linspace(0.,np.pi,8))+.043*np.cos(s/12.70)
            D.append(cord(warp(p,s,X,h),.128,N=9))
        for lo,hi in TAPER:
            for a in np.arange(lo+3.54,hi-3.18,4.18):
                s=a+np.linspace(-.88,.88,7);X=side*np.full(s.shape,6.75)
                h=1.65+.10*np.sin(np.linspace(0.,np.pi,7))
                D.append(cord(warp(p,s,X,h),.115,N=9))
    for a in (20.,330.,344.3):
        for x in np.linspace(-11.,11.,14):
            s=np.full(7,a)+np.linspace(-.30,.30,7)
            X=x+.21*np.sin(np.linspace(0.,np.pi,7))
            h=1.06+.113*np.sin(np.linspace(0.,np.pi,7))
            D.append(cord(warp(p,s,X,h),.136,N=9))
    V,F=concat(D)
    return V,F,stack(V[:,0]/49.,V[:,1]/49.)

def fiber(q,r,N=8):
    d=unit(np.gradient(q,axis=0))
    first=np.eye(3)[np.argmin(abs(d[0]))]
    u0=unit(np.cross(d[0],first));U=[]
    for j in range(len(q)):
        u0=unit(u0-np.dot(u0,d[j])*d[j]);U.append(u0)
    U=np.asarray(U);W=unit(np.cross(d,U))
    a=np.arange(N)*TAU/N
    v=q[:,None,:]+r*(U[:,None,:]*np.cos(a)[None,:,None]+W[:,None,:]*np.sin(a)[None,:,None])
    return tube(np.arange(len(q)),a,v)

def pile(p,hook):
    G=[];t=np.linspace(0.,1.,13)
    uarr=np.arange(-12.9,13.01,1.90)
    ss=np.arange(8.22,57.7,2.03) if not hook else np.arange(HOOK[0]+2.15,HOOK[1]-1.53,2.03)
    for i,a in enumerate(ss):
        for j,x in enumerate(uarr):
            u0=x+.24*np.sin(i*2.13+j*.92)
            S0=a+((j%2)-.5)*.630+.13*np.sin(1.15*j)
            if hook:
                sr=np.array((-.58,-.51,-.47,-.43,-.32,-.12,.09,.27,.40,.46,.43,.34,.21))
                h=-np.array((1.44,1.55,1.72,1.92,2.08,2.18,2.22,2.20,2.13,2.04,1.97,1.94,1.91))
                s=S0+sr
                shape=u0+.13*(t-.5)
            else:
                s=S0-.65+1.30*t
                shape=u0+.18*np.sin(t*np.pi)+.32*(t-.5)
                h=1.47+.690*np.sin(np.pi*t)**.87
            q=warp(p,s,shape,h)
            v,f=fiber(q,.096 if hook else .087)
            G.append((v,f))
    v,f=concat(G);return v,f,stack(v[:,0]/19.,v[:,1]/19.)

def tug(p):
    s=np.linspace(342.1,369.4,90)
    a=TAU*np.arange(28)/28.;c=np.cos(a);k=np.sin(a)
    mid=cubic(s,[342.1,345.1,351.8,357.3,362.2,367.,369.4],
              [.70,.83,1.70,2.71,3.00,2.84,2.53])
    w=cubic(s,[342.1,346.2,353.,360.1,365.6,367.6,369.4],[4.9,7.4,8.00,7.12,5.94,3.02,2.10])
    X=w[:,None]*np.sign(c)*abs(c)**.60
    ridges=.14*np.cos((s-345.9)*TAU/2.27)*S((s-353.)/2.4)*S((365.-s)/2.8)
    h=mid[:,None]+(0.77+ridges[:,None])*np.sign(k)*abs(k)**.51
    v,f=tube(s,a,warp(p,s[:,None],X,h))
    return v,f,uv(np.broadcast_to(s[:,None],X.shape),X).reshape(-1,2)

MATS={
    "body":("Ember Mile / ribbed cinnabar recycled webbing",(.229,.070,.043),.76,.23,"cloth"),
    "edge":("Ember Mile / deep russet selvedge",(.105,.030,.024),.88,.17,"edge"),
    "strip":("Ember Mile / smoked silver high-contrast laminated cloth",(.336,.335,.315),.44,.11,"silver"),
    "dock":("Ember Mile / espresso hook and loop tapes",(.065,.036,.027),.87,.15,"dock"),
    "tug":("Ember Mile / terracotta molded pull tab",(.218,.059,.033),.62,.09,"pull"),
    "sew":("Ember Mile / warm flax bartack stitching",(.310,.165,.111),.82,.16,"thread"),
}
def design():
    for p in (0,1):
        g,ids=ground(p)
        for n,k,G,mi in (
           ("Rounded_recycled_wrap","body",g,ids),
           ("Two_split_silver_panels","strip",join([panel(p,a,b,8.45,1.34,.283) for a,b in TAPER]),None),
           ("Loop_landing_backing","dock",panel(p,*LOOP,14.56,1.252,.290),None),
           ("Hook_underside_backing","dock",panel(p,*HOOK,14.32,-1.23,.293),None),
           ("Raised_loop_pile","dock",pile(p,False),None),
           ("Curved_hook_pile","dock",pile(p,True),None),
           ("Independent_stitched_edges","sew",sewn(p),None),
           ("Molded_pull_end","tug",tug(p),None)):
            yield NMODE[p]+"_"+n,k,G,mi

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
    rng=np.random.default_rng(242+len(k))
    gain=1.
    if k=="silver":
        p.inputs["Metallic"].default_value=.30
        p.inputs["Coat Weight"].default_value=.19
        p.inputs["Coat Roughness"].default_value=.38
        texture=.061*np.cos(TAU*U*112)*np.cos(TAU*V*114)+.023*rng.standard_normal(U.shape)
    elif k=="dock":
        texture=.095*np.cos(TAU*U*29.)*np.cos(TAU*V*37.)+.08*rng.standard_normal(U.shape)
    elif k=="pull":
        p.inputs["Specular IOR Level"].default_value=.37
        texture=.043*np.cos(TAU*(U*61.+V*78.))+.027*rng.standard_normal(U.shape)
    else:
        tex=.089*np.cos(TAU*U*61.)*(.63+.37*np.cos(TAU*V*57.))+.055*np.sin(TAU*V*59.)
        texture=tex+.034*np.cos(TAU*(7.*U+22.*V))+.028*rng.standard_normal(U.shape)
    c=np.asarray(c)
    I=img(n+" / original woven or lightly textured facing",c[None,None,:]*(gain+texture[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=3380.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.25 if k in ("cloth","dock") else .12
    bump.inputs["Distance"].default_value=.000121
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric webbing, bound edge and optical facing UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Matched cycling trouser retaining straps; one ready to wrap, one latched at a fixed example circumference without people or props."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["edge"]] if k=="body" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="body":o["construction"]="Rounded low-profile webbing with true hook-and-loop layers; keep away from rotating bicycle parts in the display."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H242 BUILD COMPLETE",out,flush=True)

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
    q,_,_,_=Q.ray_cast(Vector(tuple(p)),Vector(tuple(d)),L)
    return None if q is None else np.array(tuple(q),dtype=float)
def one_fit(Q,p,r):
    pre=NMODE[p]+"_"
    (v,E)=Q[pre+"Rounded_recycled_wrap"]
    (_,T)=Q[pre+"Two_split_silver_panels"]
    (_,LP)=Q[pre+"Loop_landing_backing"];(_,HP)=Q[pre+"Hook_underside_backing"]
    (VL,L)=Q[pre+"Raised_loop_pile"];(VH,H)=Q[pre+"Curved_hook_pile"]
    (VP,P)=Q[pre+"Molded_pull_end"]
    proj=[]
    for lo,hi in TAPER:
        for a in np.linspace(lo+6.5,hi-6.5,9):
            C,_,n=tick(p,a)
            q=ray(T,C+4.*n,-n,5.);e=ray(E,C+4.*n,-n,5.)
            assert q is not None and e is not None,("reflective insert on cloth",a,q,e)
            dia=float((q-e)@n);proj.append(dia)
    assert .39<min(proj)<max(proj)<.82,(p,min(proj),max(proj))
    # Break is a real gap between two flexible laminated sections.
    for a in np.linspace(TAPER[0][1]+.9,TAPER[1][0]-.9,7):
        C,_,n=tick(p,a)
        assert ray(T,C+2.*n,-n,1.9) is None and ray(E,C+2.*n,-n,1.9) is not None
    z=[];co=[];steps=[]
    if p:
        for a in np.arange(144)*TAU/144.:
            m=CLOSED+np.array((0.,0.,21.07))
            n=np.asarray((np.cos(a),np.sin(a),0.))
            e=ray(E,m,n,65.)
            assert e is not None,("clear closed cuff area",a)
            co.append(e)
        AR=np.asarray(co);circ=float(np.linalg.norm(np.roll(AR,-1,axis=0)-AR,axis=1).sum())
        assert 285.<circ<298.,circ
        for x in np.linspace(-23.,23.,7):
            for y in np.linspace(-23.,23.,7):
                C=CLOSED+np.array((x,y,43.))
                assert ray(E,C,(0,0,-1),47.) is None,("cuff physically occluded",x,y)
        hooks_s=np.linspace(HOOK[0]+3.5,HOOK[1]-3.5,18)
        for s in hooks_s:
            C,B,n=tick(p,s-PER)
            for u in (-7.4,0.,7.4):
                m=C+B*u+2.*n
                l=ray(LP,m,-n,2.3);h=ray(HP,m,n,2.8)
                e1=ray(E,m,-n,2.7);e2=ray(E,m,n,2.7)
                assert all(x is not None for x in (l,h,e1,e2)),(p,s,u,l,h,e1,e2)
                z.append(float((h-l)@n));steps.append(float((e2-e1)@n))
        assert .73<min(z)<max(z)<.92,(min(z),max(z))
        assert 1.66<min(steps)<max(steps)<2.04,(min(steps),max(steps))
        def radial_surface(x,late=False):
            d=x[:,:2]-CLOSED[:2]
            a=(np.arctan2(d[:,1],d[:,0])-PHI)%TAU
            ss=a*PER/TAU
            if late:ss+=PER
            return np.linalg.norm(d,axis=1)-local_radius(ss)
        loop=float(radial_surface(VL).max());hook=float(-radial_surface(VH,True).min())
        assert 2.18<loop<2.31 and 2.24<hook<2.37,(loop,hook)
        interpenetration_envelope=loop+hook-RADIAL_STEP
        assert .47<interpenetration_envelope<.72,interpenetration_envelope
    else:
        C,_,n=tick(p,0.)
        e=ray(E,C+5.*n,-n,6.);assert e is not None and e[0]<-176.8
        C,_,n=tick(p,LEN-.16)
        b=ray(E,C+5.*n,-n,6.);assert b is not None and b[0]>176.8
        end=float(VP[:,0].max()-v[:,0].max())
        assert 12.8<end<14.3,end
        assert v[:,0].max()-v[:,0].min()>352.0
        d,_,dv=tick(p,332.)
        assert ray(HP,d-6.*dv,dv,10.) is not None
        c,_,dv=tick(p,29.)
        assert ray(LP,c+6.*dv,-dv,10.) is not None
    return dict(insert_surface_rise_mm=[min(proj),max(proj)],real_split_panels=True,
        cuff_inner_circumference_mm=circ if p else None,
        stacked_backing_gap_mm=[min(z),max(z)] if p else None,
        webbing_to_webbing_gap_mm=[min(steps),max(steps)] if p else None,
        opposed_pile_depth_overlap_mm=interpenetration_envelope if p else None,
        opposing_clearance_bore_probes=54 if p else 0,
        graspable_open_pull_overhang_mm=end if not p else None)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==16
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(i.vertices) for i in o.data.polygons]
        q=topology(v,f);V=vol(v,f)
        assert q==0 and V>.44 and np.isfinite(v).all(),(name,q,V)
        assert o.data.uv_layers and len(o.data.materials)==(2 if k=="body" else 1)
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["function"]={NMODE[p]:one_fit(Q,p,r) for p in (0,1)}
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H242 AUDIT PASS",mode,raw,flush=True)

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
    reverse=view in ("closure","back")
    if reverse:
        for o in parts:
            if o.name.startswith("Open_"):
                o.rotation_euler.x+=math.pi
                o.location.y+=2.*OPEN_Y*M
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00056-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / charcoal-walnut cotton canvas")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.028,.020,.022,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.293,-.323,.422),18.7,.190,.303,(1.,.934,.866)),
        ("Fine rear rim",(.301,.220,.363),17.8,.128,.267,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.222,-.182,.138),5.9,.112,.162,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.018,.011))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Ember Mile / textured webbing product record")
    o=bpy.data.objects.new("Ember Mile / textured webbing product record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    def at(p,t,u,h):
        C=warp(p,t,u,h)*M
        if reverse and not p:
            C[1]=2.*OPEN_Y*M-C[1];C[2]*=-1
        C[2]+=.00056-z
        return C
    if view=="closure":
        C=at(0,326.6,0.,-1.66);o.location=Vector(tuple(C+(.073,-.084,.092)));aim(o,C);d.ortho_scale=.109
    elif view=="landing":
        C=at(0,29.5,0.,1.67);o.location=Vector(tuple(C+(-.049,-.056,.115)));aim(o,C);d.ortho_scale=.106
    elif view=="hero":
        o.location=(.225,-.360,.737);aim(o,(0.,-.015,.018));framed(o,parts,size)
    elif view=="back":
        o.location=(.244,.221,.621);aim(o,(0.,-.013,.022));framed(o,parts,size)
    else:
        C=at(1,315.2,0.,1.27);o.location=Vector(tuple(C+(.133,.065,.062)));aim(o,C);d.ortho_scale=.111
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.61
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H242 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","closure","landing"),nargs="?")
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
