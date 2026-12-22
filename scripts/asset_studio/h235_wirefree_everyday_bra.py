"""H235 Petal: original adult wireless everyday T-shirt bra, editorial ghost display.
Construction references only, not vendor patterns, materials, geometry or artwork:
https://www.uniqlo.com/us/en/products/E482661-000/00
https://wacoal-america.com/collections/shallow-top-full-bottom-bras/products/future-foundation-wire-free-t-shirt-bra-heather
Two padded hollow spacer cups, continuous wireless cradle, threaded size
adjusters and a physically engaged two-hook three-position back closure.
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

ASSET="H235";STEM="h235-petal-wirefree-everyday-bra";M=.001;TAU=math.tau
RIBX=168.4;RIBY=104.5;XC=82.4;SL=.727;EX=(-12.1,-4.4,3.6);EZ=(21.7,36.2)
A0=np.array((0.,.20,.38,.57,.82,1.02,1.21,1.43,1.64,1.93,2.22,2.47,2.74,math.pi))
ZTOP=(53.2,41.,25.7,17.6,24.8,42.1,57.3,64.3,62.,55.,46.5,44.9,42.7,44.3)
ZBOT=(1.8,1.5,1.8,2.0,2.5,3.41,5.,6.8,8.1,8.3,8.63,8.8,9.0,9.4)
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

def solid_sheets(out,inside,f):
    p=np.asarray(out);q=np.asarray(inside);n=len(p)
    edge={}
    for a in f:
        for i,j in zip(a,a[1:]+a[:1]):
            k=tuple(sorted((i,j)))
            if k in edge:
                assert edge[k]==(j,i),(i,j)
                del edge[k]
            else:edge[k]=(i,j)
    F=f+[tuple(n+i for i in a[::-1]) for a in f]
    F.extend((j,i,i+n,j+n) for i,j in edge.values())
    return data(np.concatenate((p,q)),F),len(f)

def cup_point(s,r,a,w=0.):
    r,a=np.broadcast_arrays(r,a)
    m=XC+(72.78+1.4*np.sin(a))*r*np.cos(a)+.87*r*r*np.cos(2.*a)
    z=72.4+(55.9+4.75*np.cos(a))*r*np.sin(a)+6.56*r*r*np.cos(a)-3.36*r*r*np.sin(a)**2
    rz=np.clip(1.-r*r,0.,1.)
    # Smooth intact microfiber surface with no human detail. Inward face is
    # a proportional shallow bowl, not a solid convex volume.
    h=(44.65+2.64*r*np.sin(a-.21))*rz**1.34
    y=1.6-RIBY*np.sqrt(np.maximum(1.-(m/RIBX)**2,.018))-h+w
    z+=.37*r*r*np.sin(3*a+.3)+.71*(1.-rz)*r*np.sin(a)
    return stack(s*m,y,z)

def cup(s):
    a=(np.arange(204)+.291)*TAU/204;n=len(a)
    r=np.r_[.024,.049,.082,np.linspace(.112,.963,60),.974,.982,.989,.995,1.]
    A=cup_point(s,r[:,None],a[None,:]);v=np.concatenate((cup_point(s,0.,0.)[None,:],A.reshape((-1,3))))
    F=[(0,1+i,1+(i+1)%n)for i in range(n)]
    for ib in range(len(r)-1):F.extend(rows(1+ib*n,1+(ib+1)*n,n))
    wall=1.40+1.73*(1.-r*r)**.68
    w=np.r_[3.13,np.repeat(wall,n)]
    inner=v+stack(np.zeros_like(w),w,np.zeros_like(w))
    return solid_sheets(v,inner,F)

def band_at(a,t,d=0.):
    a,t=np.broadcast_arrays(a,t)
    p=abs(a)
    z1=cubic(p,A0,ZTOP);z0=cubic(p,A0,ZBOT)
    y0=1.6-(RIBY+d)*np.cos(a)
    x=(RIBX+d+.48*np.sin(.08*z1+5*a))*np.sin(a)
    z=z0+(z1-z0)*t+.65*np.sin(6*a+.18)*np.sin(math.pi*t)**2
    return stack(x,y0,z)

def wing():
    u=np.linspace(-math.pi+.111,math.pi-.111,338);t=np.linspace(1.,0.,28)
    U,T=np.meshgrid(u,t);p=band_at(U,T);m=len(u)
    f=[(j*m+i,(j+1)*m+i,(j+1)*m+i+1,j*m+i+1)for j in range(len(t)-1)for i in range(m-1)]
    return thick(p.reshape((-1,3)),f,1.84)

def cradle(s):
    a=np.linspace(math.pi-.41,TAU+.385,187)
    r=np.array((.966,.98,.995,1.008,1.025,1.052,1.075,1.090,1.101))
    A,R=np.meshgrid(a,r)
    p=cup_point(s,R,A,w=-.53+.1*np.sin(A))
    P=p.copy();P[:,:,1]+=1.65
    n=len(a)
    f=[(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1)for j in range(len(r)-1)for i in range(n-1)]
    return solid_sheets(p.reshape((-1,3)),P.reshape((-1,3)),f)[0]

def rounded_pad(x0,x1,z0,z1,y,overshoot):
    a=(np.arange(72)+.278)*TAU/72
    co=np.cos(a);si=np.sin(a);p=.413
    xx=np.sign(co)*abs(co)**p*(x1-x0)*.5
    zz=np.sign(si)*abs(si)**p*(z1-z0)*.5
    xc=(x0+x1)*.5;zc=(z0+z1)*.5
    def P(w,k):
        x=xc+k*xx;z=zc+k*zz
        return stack(x,y+w-overshoot*S((abs(x)-19.0)/9.5),z)
    M=[P(w,k) for w,k in ((-1.18,.948),(-.88,.989),(-.49,1.),(.31,1.),(.71,.990),(1.14,.950))]
    cap=[tuple(range(len(a))),tuple(range(len(a)*len(M)-1,len(a)*(len(M)-1)-1,-1))]
    f=[p for j in range(len(M)-1) for p in rows(j*len(a),(j+1)*len(a),len(a))]
    return data(np.concatenate(M),f+cap),P(.99,.915)

def eye_units():
    S0=[];a=(np.arange(63)+.21)*TAU/63
    for x in EX:
        for z in EZ:
            p=stack(x+2.14*np.cos(a),110.65-2.36*np.sin(a)**6,z+3.36*np.sin(a))
            S0.append(cord(p,.531,True,N=12))
    return concat(S0)

def eye_bridges():
    pairs=[]
    for x in EX:
        for z in EZ:
            p=stack(x+np.array((-1.62,-.833,.01,.81,1.61)),np.array((108.14,108.93,109.14,108.96,108.17)),np.full(5,z+3.12))
            q=p-np.array((0.,.09,6.25))
            pairs.extend((cord(p,.291,N=8),cord(q,.291,N=8)))
    return concat(pairs)

def hook_curve(z):
    return np.array([(15.97,109.72,z+.09),(13.38,110.62,z+.09),(10.72,112.18,z+.06),
        (8.72,112.45,z+.03),(6.73,112.14,z+.013),(5.01,111.60,z+.012),(4.03,110.84,z+.024),
        (3.82,110.10,z+.03),(4.04,109.25,z+.03),(4.90,108.91,z+.03),(5.93,108.76,z+.04),(6.78,108.77,z+.05)])

def hook_units():
    def g(p):
        A=np.r_[0.,np.cumsum(np.linalg.norm(p[1:]-p[:-1],axis=1))]
        x=np.linspace(0.,A[-1],68)
        return stack(*(cubic(x,A,p[:,i]) for i in range(3)))
    return concat([cord(g(hook_curve(z)),.482,N=12) for z in EZ])

def strap_anchors(s):
    a=cup_point(s,.972,1.029,w=.66)
    b=band_at(s*2.521,.884,d=-.42)
    c=a+np.array((s*2.81,-19.74,172.8))
    d=b+np.array((s*17.11,27.31,259.6))
    return a,c,d,b

def spline(P,t):
    a,b,c,d=P
    t=np.asarray(t)[...,None]
    return (1-t)**3*a+3.*(1-t)**2*t*b+3.*(1-t)*t*t*c+t**3*d

def frame(s):
    q=strap_anchors(s);C=spline(q,SL)
    d=(spline(q,SL+.00027)-spline(q,SL-.00027))/.00054
    T=unit(d)
    E=unit(np.array((1.,0.,0.))-T*T[0])
    N=unit(np.cross(E,T))
    return C,E,T,N,np.linalg.norm(d)

def strap_path(s,t):
    anchors=strap_anchors(s);C,E,T,N,V=frame(s)
    t=np.asarray(t);P=spline(anchors,t)
    v=(t-SL)*V
    blend=1.-S((abs(v)-11.1)/12.15)
    p=P+blend[...,None]*(C+v[...,None]*T-P)
    # Through the centre of the first slot, over the middle bar and under
    # the trailing rail. Slope is gentle enough to preserve ribbon thickness.
    w=-2.64+5.39*(1.-S((abs(v)-1.95)/3.68))
    p+=blend[...,None]*w[...,None]*N
    return p

def strap_mesh(s):
    t=np.linspace(0.,1.,377)
    P=strap_path(s,t);T=unit(strap_path(s,np.minimum(1.,t+.00027))-strap_path(s,np.maximum(0.,t-.00027)))
    C,E0,T0,N0,speed=frame(s)
    near=1.-S((abs((t-SL)*speed)-11.8)/11.0)
    u=(1.-near[:,None])*np.array((1.,0.,0.))+near[:,None]*E0
    E=unit(u-np.sum(u*T,axis=1)[:,None]*T)
    N=unit(np.cross(E,T))
    a=(np.arange(28)+.321)*TAU/28.
    co=np.cos(a);si=np.sin(a)
    W=(8.41+.48*np.sin(math.pi*t)**2+.073*np.sin(TAU*9*t))[:,None]
    X=np.sign(co)*abs(co)**.57;Y=np.sign(si)*abs(si)**.58
    v=P[:,None,:]+W[:,:,None]*X[None,:,None]*E[:,None,:]+.597*Y[None,:,None]*N[:,None,:]
    n=len(a);m=len(t)
    f=[q for j in range(m-1) for q in rows(j*n,(j+1)*n,n)]
    f.extend((tuple(range(n)),tuple(range(m*n-1,(m-1)*n-1,-1))))
    return data(v.reshape((-1,3)),f)

def slider_basic():
    a=np.arange(80)*TAU/80.+math.pi/4
    co=np.cos(a);si=np.sin(a);den=np.maximum(abs(co),abs(si))
    pieces=[]
    for s in (-1,1):
        # Two halves share the exact horizontal bar edge. Both eyelets are
        # genuine rounded slots with constant-taper entrance chamfers.
        x=12.18*co/den;t=s*3.780+si/den*3.780
        rim0=(abs(x)/12.18)**9*(abs(t)/7.56)**10
        x-=np.sign(x)*1.23*rim0;t-=np.sign(t)*.91*rim0
        uu=np.sign(co)*abs(co)**.44;vv=np.sign(si)*abs(si)**.46
        ey=s*3.754
        L=[stack(.966*x,.966*t,np.full_like(a,-1.009)),stack(10.24*uu,ey+2.19*vv,np.full_like(a,-1.009)),
           stack(9.88*uu,ey+1.94*vv,np.full_like(a,-.562)),stack(9.88*uu,ey+1.94*vv,np.full_like(a,.562)),
           stack(10.24*uu,ey+2.19*vv,np.full_like(a,1.009)),stack(.966*x,.966*t,np.full_like(a,1.009))]
        n=len(a);pieces.append((np.concatenate(L),[p for k in range(len(L)-1) for p in rows(k*n,(k+1)*n,n)]))
        for i in range(n):
            j=(i+1)%n
            if abs(t[i])<1.e-10 and abs(t[j])<1.e-10:continue
            P=[stack(f*x[[i,j]],f*t[[i,j]],np.full(2,z))
               for f,z in ((.966,-1.009),(.995,-.773),(1.,-.500),(1.,.500),(.995,.773),(.966,1.009))]
            pieces.append((np.concatenate(P),[(2*k+3,2*k+2,2*k,2*k+1)for k in range(len(P)-1)]))
    v=[];f=[];lookup={}
    for a,b in pieces:
        q=[]
        for p in a:
            k=tuple(np.round(p,7))
            if k not in lookup:lookup[k]=len(v);v.append(p)
            q.append(lookup[k])
        f.extend(tuple(q[i] for i in r) for r in b)
    return data(v,f)

def sliders():
    v,f=slider_basic()
    result=[]
    for s in (-1,1):
        C,E,T,N,_=frame(s)
        result.append((v@np.stack((E,T,N))+C,f))
    return concat(result)

def design():
    L,l=cup(-1);R,r=cup(1)
    p0,st0=rounded_pad(-27.9,7.52,7.92,46.1,106.8,1.64)
    p1,st1=rounded_pad(9.88,27.7,8.81,45.61,109.38,5.42)
    # Low visibility stitch thread only at the perimeter and at the eye
    # feet. The measured plain ring spaces remain unobstructed.
    a=(np.arange(160)+.416)*TAU/160.
    trim=[cord(cup_point(i,np.full_like(a,.996),a,w=-.35),.877,True,N=8) for i in (-1,1)]
    U=np.linspace(-math.pi+.117,math.pi-.117,328)
    trim.append(cord(band_at(U,np.full_like(U,.08),.48),.740,N=8))
    trim.append(cord(band_at(U,np.full_like(U,.955),.46),.651,N=8))
    trim.extend((cord(st0,.391,True,N=8),cord(st1,.391,True,N=8),eye_bridges()))
    return [('01 / Left hollow spacer cup and lining','cup',L,l),
            ('02 / Right hollow spacer cup and lining','cup',R,r),
            ('03 / Soft wireless cradle and broad elastic side wings','elastic',concat((wing(),cradle(-1),cradle(1))),None),
            ('04 / Closure tapes with rolled edges','elastic',concat((p0,p1)),None),
            ('05 / Adjustable elastic lengths threaded through both slots','strap',concat((strap_mesh(-1),strap_mesh(1))),None),
            ('06 / Rounded square double-slot strap slides','metal',sliders(),None),
            ('07 / Two rows of three sewn eyelets','metal',eye_units(),None),
            ('08 / Two engagement hooks in the active position','metal',hook_units(),None),
            ('09 / Neck finish, bottom comfort seam and closure stitching','thread',concat(trim),None)]

MATS={
  "cup":("01 Petal warm rose-beige spacer microfibre",(.326,.161,.122),.82,.12),
  "lining":("02 Cocoa-petal brushed inner cup lining",(.227,.113,.097),.87,.17),
  "elastic":("03 Soft warm smoky rose elastic cradle",(.239,.104,.088),.86,.16),
  "strap":("04 Deep muted rose elastic adjustable bands",(.217,.090,.088),.84,.13),
  "metal":("05 Rounded satin bronze garment hardware",(.357,.191,.105),.34,.00),
  "thread":("06 Muted almond-sienna trim thread",(.317,.155,.108),.88,.10),
}
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def fabric(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if k=="metal":
        p.inputs["Metallic"].default_value=.81
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    ru=(U*(70 if k!="strap" else 57)+.072*np.sin(TAU*9*V))%1.
    rv=(V*71+.044*np.cos(TAU*13*U))%1.
    x=(2.*ru-1.);yz=.18+.69*(abs(x)**1.27)
    tip=abs(((rv-yz+.5)%1.)-.5)
    y1=np.exp(-(tip/.068)**2);y2=np.exp(-((tip-.073)/.092)**2)
    wrap=.085*y1-.035*y2+.033*np.sin(TAU*ru)*y1
    rng=np.random.default_rng(235+len(k))
    grain=rng.normal(0.,.018,size=U.shape)
    fleck=((np.cos(TAU*(12*V+17*U))+.81*np.cos(TAU*(21*U-4*V))+.53*np.sin(TAU*(31*U+12*V))))
    ff=wrap+grain+.039*fleck+.017*np.cos(TAU*(112*U+171*V))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    img0=d.new("ShaderNodeTexImage");img0.image=img(n+" / original matte spacer microfibre and elastic albedo",color)
    l.new(img0.outputs["Color"],p.inputs["Base Color"])
    b=d.new("ShaderNodeBump");b.inputs["Strength"].default_value=.173;b.inputs["Distance"].default_value=.000113
    f=d.new("ShaderNodeTexNoise");f.inputs["Scale"].default_value=3118.;f.inputs["Detail"].default_value=2.5
    tv=d.new("ShaderNodeTexCoord");l.new(tv.outputs["Object"],f.inputs["Vector"])
    l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,indices=None):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for p in materials:a.materials.append(p)
    if indices is not None:a.polygons.foreach_set("material_index",indices)
    u=a.uv_layers.new(name="Portable spacer microfibre and folded elastic UV")
    az=(np.arctan2(v[:,0]-1.1,-v[:,1])+math.pi)/TAU
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    if n[:2] in ("01","02"):
        uv=stack((v[ids,0]+169.)/133.,v[ids,2]/124.)
    else:
        uv=stack(az[ids].copy(),v[ids,2]/125.)
    for p in a.polygons:
        I=slice(p.loop_start,p.loop_start+p.loop_total)
        if n[:2] not in ("01","02") and np.ptp(uv[I,0])>.5:uv[I,0]+=uv[I,0]<.5
    if n[:2] not in ("01","02"):uv[:,0]*=5.14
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Wireless everyday T-shirt bra, closed pose, independent contoured cups, adjustable elastic hardware, no wearer."
    mats={k:fabric(*p,k) for k,p in MATS.items()}
    for name,k,g,p in design():
        if k=="cup":
            ids=np.ones(len(g[1]),dtype=np.int32);ids[:p]=0
            o=obj(name,g,[mats[k],mats["lining"]],ids)
            o["construction"]="Padded hollow spacer cup without underwire; independent brushed inner face."
        else:obj(name,g,[mats[k]])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H235 BUILD COMPLETE",out,flush=True)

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


def audit(out,mode):
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(s.objects)==9
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and o.data.materials
        if o.name[:2] in ("01","02"):assert len(o.data.materials)==2
        k=o.name[:2];e=topology(v,f);V=vol(v,f)
        assert e==0 and V>0,(o.name,e,V)
        Q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==9
    def hit(k,p,d,m=500.):
        d=np.asarray(d);p=np.asarray(p);t=0.;R=[]
        while t<m and len(R)<9:
            _,_,_,h=Q[k][1].ray_cast(tuple(p+t*d),tuple(d),m-t)
            if h is None:break
            R.append(t+h);t+=h+.018
        return np.asarray(R)
    cupwalls=[];depth=[];clear=[];slot_w=[];front_fit=[];back_fit=[]
    for i,sgn in enumerate((-1,1),start=1):
        k=f"0{i}"
        for x,z in ((54.,52.43),(80.46,64.53),(105.50,74.26),(117.31,90.25),(81.38,102.45)):
            xx=sgn*x;y0=1.6-RIBY*math.sqrt(1.-(x/RIBX)**2)
            H=hit(k,(xx,-194.711,z),(0.,1.,0.),207.7)
            assert len(H)==2 and 2.63<H[1]-H[0]<3.32,(k,x,z,H)
            assert 22.7<y0+194.711-H[1]<47.4,(k,x,z,H,"real rear cup clearance")
            depth.append(float(y0+194.711-H[1]));cupwalls.append(float(H[1]-H[0]))
        A,_,_,B=strap_anchors(sgn)
        H=hit(k,(A[0],-180.217,A[2]),(0.,1.,0.),146.0)
        assert len(H)==2 and H[0]-.19<A[1]+180.217<H[1]+.19,(i,H,A,"sewn into molded cup rim")
        front_fit.append(float(A[1]+180.217-H[0]))
        H=hit("03",(B[0],130.17,B[2]),(0.,-1.,0.),65.)
        assert len(H)>=2 and H[0]-.30<130.17-B[1]<H[1]+.30,(i,H,B,"sewn into elastic wing")
        back_fit.append(float(130.17-B[1]-H[0]))
        C,E,T,N,_=frame(sgn)
        for t in (-3.581,3.62):
            for x in (-7.85,-4.33,.192,4.41,7.86):
                p=C+x*E+t*T+12.*N
                H=hit("06",p,-N,24.1)
                assert not len(H),(i,x,t,H,"true open rectangle slide slot")
            for sg in (-1,1):
                H=hit("06",C+t*T+.067*N,sg*E,14.)
                assert len(H)==2 and 9.67<H[0]<10.11,(i,sg,t,H)
                slot_w.append(float(H[0]))
        for t in (-6.755,-.312,.371,6.814):
            for x in (-7.36,.173,7.72):
                p=C+x*E+t*T+12.*N
                a=hit("06",p,-N,24.1);b=hit("05",p,-N,24.1)
                assert len(a)==len(b)==2,(i,x,t,a,b)
                gap=(b[0]-a[1]) if abs(t)>5. else (a[0]-b[1])
                assert .48<gap<2.35,(i,x,t,gap)
                clear.append(float(gap))
        for t in (-4.137,4.227):
            a=hit("05",C+t*T+12.*N,-N,24.1)
            assert len(a)==2 and a[0]<12. and a[1]>12.,(i,t,a,"elastic actually passes through the plate")
    openeyes=0;locked=[]
    for x in EX:
        for z in EZ:
            for off in (-.571,-.01,.643):
                P=(x+off,115.907,z+.117)
                e=hit("07",P,(0.,-1.,0.),14.)
                assert not len(e),(x,z,off,e)
                openeyes+=1
            wall=hit("07",(x+2.057,115.913,z+.107),(0.,-1.,0.),14.)
            assert len(wall)==2 and 4.64<wall[0]<5.17 and 5.55<wall[1]<6.2,(x,z,wall,"eye wire side")
            if x==EX[-1]:
                p=(x+.697,115.907,z+.106)
                h=hit("08",p,(0.,-1.,0.),14.)
                b=hit("04",p,(0.,-1.,0.),15.0)
                assert len(h)==4 and len(b)==2 and h[0]<5.05 and h[-1]>6.49 and h[-1]<b[0]-.34,(z,h,b)
                locked.append(float(b[0]-h[-1]))
            else:
                assert not len(hit("08",(x+.61,115.907,z+.126),(0.,-1.,0.),14.))
    V=np.concatenate([a[0] for a in Q.values()]);D=np.ptp(V,axis=0)
    assert 337.8<D[0]<340.7 and 247.1<D[1]<251.7 and 240.3<D[2]<246.3,D
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=len(parts),
           posed_dims_mm=D.tolist(),real_cup_surface_gauges=len(cupwalls),
           padded_cup_wall_mm=[min(cupwalls),max(cupwalls)],real_hollow_depth_mm=[min(depth),max(depth)],
           fitted_front_strap_seats_mm=front_fit,fitted_rear_strap_seats_mm=back_fit,
           true_slider_apertures=4,slider_slot_w_mm=[2*min(slot_w),2*max(slot_w)],
           physical_strap_hardware_clearance_mm=[min(clear),max(clear)],
           clear_hook_and_eye_path_checks=openeyes,eyelet_rows=2,eyelet_adjustment_positions=3,
           hooked_in_current_pose=len(locked),hook_tip_to_tape_clearance_mm=locked,
           note="One adult wire-free everyday bra, fixed rest closure pose, not rigged. No wearer or biometric mesh.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H235 AUDIT PASS",raw,flush=True)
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
    for o in parts:o.location.z+=.009-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark ink and plum brushed dressing surface")
    stage.diffuse_color=(.022,.019,.023,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed spacer microfibre",(-.458,-.542,.464),16.9,.263,.434,(1.,.934,.866)),
        ("Fine rear rim",(.413,.358,.422),10.8,.151,.394,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.314,-.378,.212),4.4,.221,.257,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.008,.137))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed spacer microfibre studio record")
    o=bpy.data.objects.new("Washed spacer microfibre studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="slide":
        C=frame(1)[0]*M;C[2]+=.009-z
        o.location=Vector(tuple(C+(.092,.198,.087)));aim(o,C);d.ortho_scale=.143
    elif view=="clasp":
        o.location=(.032,.367,.086);aim(o,(.002,.110,.039));d.ortho_scale=.087
    elif view=="hero":
        o.location=(.272,-.734,.408);aim(o,(0.,-.013,.132));framed(o,parts,size)
    elif view=="back":
        o.location=(-.286,.703,.366);aim(o,(0.,.007,.126));framed(o,parts,size)
    else:
        o.location=(.313,-.499,.327);aim(o,(.019,-.083,.102));d.ortho_scale=.407
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.67
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H235 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","clasp","slide"),nargs="?")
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
