"""H230 Sable: original washed Oxford-style long-sleeve shirt.
Functional/style refs, not vendor patterns, geometry, textures or brand marks:
https://www.alexmill.com/products/mill-shirt-in-flax-linen
https://www.everlane.com/products/mens-organic-oxford-shirt-white
Ghost-draped adult garment: real neck, shoulder, cuff and hem openings, separate collar,
front placket perforations and buttons, chest pocket, subtle rear yoke.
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
ASSET="H230";STEM="h230-sable-washed-oxford-shirt";M=.001
ZP=(0.,50.,120.,210.,300.,385.,475.,545.,617.,657.,703.,731.,758.)
XP=(224.,230.,229.,222.,216.,220.,227.,234.,236.,224.,180.,107.,72.)
YP=(116.,121.,119.,110.,109.,115.,126.,132.,129.,121.,103.,73.,59.)
ER=(3.22,3.24,3.26,3.27,3.23,3.21,3.20,3.19,3.18,3.14,2.92,2.63,2.33)
EL=(3.12,3.16,3.17,3.18,3.18,3.17,3.17,3.16,3.15,3.10,2.83,2.53,2.27)
CUT=(.448,.789,520.,687.)
END_L=(-328.,-26.,166.)
END_R=(346.,-45.,143.)
BUTTON=(133.,215.,298.,381.,467.,553.,637.)
def vol(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        a=np.asarray([p for p in f if len(p)==n])
        for k in range(1,n-1):ans+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,k]],v[a[:,k+1]]))
    return float(ans/6.)

def data(v,f):
    a=np.asarray(v,float);p=list(map(tuple,f))
    if vol(a,p)<0:p=[r[::-1] for r in p]
    return a,p

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def smooth(Z,R):
    x=np.asarray(Z);r=np.asarray(R);k=np.asarray(ZP)
    d=np.diff(r)/np.diff(k);s=np.r_[d[0],np.where(d[:-1]*d[1:]<0,0,.5*(d[:-1]+d[1:])),d[-1]]
    i=np.clip(np.searchsorted(k,x)-1,0,len(k)-2);h=k[i+1]-k[i];t=(x-k[i])/h
    return (2*t**3-3*t*t+1)*r[i]+(t**3-2*t*t+t)*h*s[i]+(-2*t**3+3*t*t)*r[i+1]+(t**3-t*t)*h*s[i+1]

def outer(u,z):
    u,z=np.broadcast_arrays(u,z)
    t=z/ZP[-1]
    az=u*np.where(u>=0,smooth(z,ER),smooth(z,EL))
    left=np.sin(az);right=np.cos(az)
    fold=3.50+6.20*(1.-t)**2
    drape=fold*(.70*np.sin(8*az+.0111*z)+.31*np.cos(12*az-.0071*z-.37))
    drape+=3.8*np.sin(3*az+.013*z)*(1.-t)
    drape+=4.1*np.exp(-((z-385.)/144.)**2)*np.sin(10*az-4.4*t)
    wrap=np.where(u>=0,5.15*np.clip((az-2.57)/.56,0.,1.)**1.9,0.)
    x=(smooth(z,XP)+drape+wrap)*left+4.6*np.sin(.0066*z-.33)*t
    y=(smooth(z,YP)+.88*drape+wrap)*right-4.2*np.sin(3.2*t)*t
    h=(31.5*np.sin(az)**2+5.1*np.sin(4*az+.26)+3.87*np.cos(6*az))*(1.-t)**6+1.2*t*np.sin(5*u)
    return stack(x,y,z+h)

def tube_skin(out,inside,mask=None):
    ny,nx,_=out.shape;n=nx*ny
    v=np.concatenate((out.reshape(-1,3),inside.reshape(-1,3)))
    if mask is None:mask=np.ones((ny-1,nx-1),dtype=bool)
    f=[]
    def valid(j,i):return 0<=i<nx-1 and 0<=j<ny-1 and mask[j,i]
    for j in range(ny-1):
        for i in range(nx-1):
            if not mask[j,i]:continue
            k=j*nx+i;p=(k,k+1,k+nx+1,k+nx)
            f.extend((p,tuple(n+a for a in p[::-1])))
            for (a,b),(a1,b1) in zip(zip(p,p[1:]+p[:1]),((j-1,i),(j,i+1),(j+1,i),(j,i-1))):
                if not valid(a1,b1):f.append((b,a,a+n,b+n))
    q=np.asarray(sorted({a for face in f for a in face}));ix={b:i for i,b in enumerate(q)}
    return data(v[q],[[ix[a] for a in p] for p in f])

def torso():
    lo,hi,b,t=CUT
    U=np.unique(np.r_[np.linspace(-1.,1.,151),-lo,-hi,lo,hi]);Z=np.unique(np.r_[np.linspace(0.,758.,143),ZP,b,t])
    u,z=np.meshgrid(U,Z)
    A=outer(u,z);az=u*np.where(u>=0,smooth(z,ER),smooth(z,EL))
    B=A-stack(2.08*np.sin(az),2.08*np.cos(az),np.zeros_like(az))
    um=.5*(U[1:]+U[:-1]);zm=.5*(Z[1:]+Z[:-1])
    mask=~((zm[:,None]>b)&(zm[:,None]<t)&(abs(um)[None,:]>lo)&(abs(um)[None,:]<hi))
    output=[]
    j=int(np.argmin(abs(Z-b)));k=int(np.argmin(abs(Z-t)))
    for s in (-1,1):
        x0,y0=sorted((s*lo,s*hi));p=int(np.argmin(abs(U-x0)));q=int(np.argmin(abs(U-y0)))
        P=[(j,a) for a in range(p,q+1)]+[(a,q) for a in range(j+1,k+1)]
        P+=[(k,a) for a in range(q-1,p-1,-1)]+[(a,p) for a in range(k-1,j,-1)]
        output.append(np.asarray([A[z,x] for z,x in P]))
    return tube_skin(A,B,mask),output

def normalize(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def sleeve(start,s):
    dst=np.array(END_R if s>0 else END_L)
    mid=start.mean(axis=0);W=normalize(dst-mid)
    # Transfer the exact armhole vertex order to the same sectional angle at
    # the sleeve mouth, then bend the drooped sleeve to its rolled cuff.
    E=np.array((0.,1.,0.));E=normalize(E-W*np.dot(E,W));D=normalize(np.cross(W,E))
    uz=(start-mid)@E;vz=(start-mid)@D
    sign=1. if np.sum(uz*np.roll(vz,-1)-np.roll(uz,-1)*vz)>0 else -1.
    steps=np.linalg.norm(np.roll(start,-1,axis=0)-start,axis=1)
    # Shoulder aperture stays exact at the seam. Arc-length reparameterizing
    # the relaxed forearm rings prevents their projected angles folding back.
    a=math.atan2(float(vz[0]),float(uz[0]))+sign*math.tau*np.r_[0.,np.cumsum(steps[:-1])]/steps.sum()
    t=np.linspace(0.,1.,78);P=[]
    for r in t:
        splay=(1-(1-r)**1.21)
        c=mid+(dst-mid)*splay+np.array((s*38.,-19.,22.))*math.sin(math.pi*r)
        rad=1.+.081*np.cos(4*a+2*r+.76)*math.sin(math.pi*r)**2 + .033*np.sin(7*a-.26+r*4.)
        rad+=.07*math.exp(-((r-.59)/.23)**2)*np.sin(a*3.14+s)
        ry=(83.8-35.4*r+2.18*r**10)*rad
        rz=(79.4-34.1*r+3.0*r**10)*rad
        ideal=c+np.cos(a)[:,None]*ry[:,None]*E+np.sin(a)[:,None]*rz[:,None]*D
        w=(1.-min(1.,r/.21))**2
        V=ideal*(1.-w)+(start+(c-mid))*w
        P.append(V)
    P=np.asarray(P);cx=P.mean(axis=1)
    inner=P-2.19*normalize(P-cx[:,None,:])
    # Remove no sleeve airway; the surface caps join only cloth-thickness at each edge.
    n=len(start);ns=len(t);V=np.concatenate((P.reshape(-1,3),inner.reshape(-1,3)));f=[]
    lo=ns*n
    for j in range(ns-1):
        for i in range(n):
            k=(i+1)%n;p=(j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i)
            f.extend((p,tuple(lo+e for e in p[::-1])))
    for j in (0,ns-1):
        for k in range(n):
            i=(k+1)%n;a0=j*n+k;b=j*n+i
            p=(a0,b,lo+b,lo+a0)
            f.append(p[::-1] if j==0 else p)
    return data(V,f),P,W

def cord(points,r=2.2,cycle=False,N=8):
    P=np.asarray(points,float);n=len(P)
    if cycle:a=np.roll(P,1,axis=0);b=np.roll(P,-1,axis=0)
    else:a=np.vstack((P[0],P[:-1]));b=np.vstack((P[1:],P[-1]))
    ax=normalize(b-a);w=np.tile((0.,0.,1.),(n,1));w[abs(ax[:,2])>.92]=(0.,1.,0.)
    u=normalize(np.cross(ax,w));v=np.cross(u,ax)
    t=np.arange(N)*math.tau/N
    Q=P[:,None,:]+r*(np.cos(t)[None,:,None]*u[:,None,:]+np.sin(t)[None,:,None]*v[:,None,:])
    f=[]
    for i in range(n if cycle else n-1):
        h=(i+1)%n
        for j in range(N):
            k=(j+1)%N;f.append((i*N+j,i*N+k,h*N+k,h*N+j))
    if not cycle:f.extend((tuple(range(N-1,-1,-1)),tuple(range((n-1)*N,n*N))))
    return data(Q.reshape(-1,3),f)

def merge(p):
    v=[];f=[]
    for a,b in p:
        n=len(v);v.extend(a);f.extend(tuple(n+j for j in x) for x in b)
    return data(v,f)


def front_at(x,z):
    # Same draped shape as the sewn panel, not a separately scaled pocket object.
    u=np.r_[np.linspace(-1.,-.48,152),np.linspace(.48,1.,152)]
    P=outer(u,z);raw=[]
    for Q in (P[:152],P[152:]):
        Q=Q[Q[:,1]<-28.]
        o=np.argsort(Q[:,0]);xx=Q[o,0];yy=Q[o,1]
        if len(xx) and xx[0]-.38<=x<=xx[-1]+.38:raw.append(float(np.interp(x,xx,yy)))
    if raw:return min(raw)
    return float(P[np.argmin(abs(P[:,0]-x)+200000.*(P[:,1]>0.)),1])

def center(z):return -4.9+1.27*math.sin(.021*z+.41)

def placket():
    X=np.unique(np.r_[np.linspace(-1.,1.,25),-.14,.14])
    Z=np.unique(np.r_[np.linspace(62.,691.,134),np.array(BUTTON)-7.74,np.array(BUTTON)+7.74])
    x,z=np.meshgrid(X,Z);a=np.array([center(v) for v in Z])[:,None]+20.6*x
    y=np.asarray([[front_at(b,k) for b in a[i]] for i,k in enumerate(Z)])
    # Buttonholes are actual tunnels through the sewn placket layer. The
    # button and fabric below may occlude them in this already-buttoned pose.
    mid=.5*(Z[1:]+Z[:-1]);l=.5*(X[1:]+X[:-1]);mask=np.ones((len(Z)-1,len(X)-1),dtype=bool)
    for k in BUTTON:
        mask[(abs(mid[:,None]-k)<7.739)&(abs(l)[None,:]<.1399)]=False
    A=stack(a,y-3.22-.52*(1.-abs(x)**4),z);B=stack(a,y+.33,z)
    return tube_skin(A,B,mask)

def neck_parts():
    u,v=np.meshgrid(np.linspace(-1.,1.,141),np.linspace(0.,1.,22))
    base=outer(u,758.)
    a=u*np.where(u>0,ER[-1],EL[-1])
    normal=stack(np.sin(a),np.cos(a),np.zeros_like(a))
    front=abs(u)**6
    A=base+normal*(1.37+1.35*v[:,:,None])+stack(0*u,0*u,v*(25.4-10.72*front))
    B=base+normal*(-1.02+.74*v[:,:,None])+stack(0*u,0*u,v*(25.4-10.72*front))
    W=tube_skin(A,B)
    p=A[-1,:,:];n=normal[-1,:,:]
    t,h=np.meshgrid(np.linspace(-1.,1.,141),np.linspace(0.,1.,29))
    departure=p[None,:,:]+n[None,:,:]*h[:,:,None]*(19.1+6.4*np.abs(t)[:,:,None])
    flare=abs(t)**7
    K=departure+stack(np.sign(t)*23.8*flare*h,-46.5*flare*h,
                      -(23.9+46.8*flare)*h+2.5*np.sin(4*t)*h)
    L=K-n[None,:,:]*(2.49+.40*h[:,:,None])
    return W,tube_skin(K,L),K[-1,:,:]

def pocket():
    u,t=np.meshgrid(np.linspace(-1.,1.,57),np.linspace(0.,1.,49))
    x=-125.2+63.0*u*(1.-.11*np.clip((.32-t)/.32,0,1.)**2)
    z=422.+149.*t+8.6*abs(u)**3*(1.-t)+3.9*u*t*t
    back=np.asarray([[front_at(x[j,i],z[j,i]) for i in range(len(x[j]))] for j in range(len(x))])
    leap=-1.40+18.7*t**2.14*np.maximum(0.,1.-abs(u)**4)**1.42
    p=stack(x,back-leap-2.38,z);b=stack(x,back-leap,z)
    return tube_skin(p,b),p

def wrists(V):
    P=V[-9:];n,m,_=P.shape
    C=P.mean(axis=1)
    W=normalize(P-C[:,None,:]);A=P+W*2.35;B=P-W*.31
    v=np.concatenate((A.reshape(-1,3),B.reshape(-1,3)))
    lo=n*m;f=[]
    for i in range(n-1):
        for j in range(m):
            k=(j+1)%m;p=(i*m+j,i*m+k,(i+1)*m+k,(i+1)*m+j)
            f.extend((p,tuple(lo+u for u in p[::-1])))
    for i in (0,n-1):
        for j in range(m):
            k=(j+1)%m;a=i*m+j;b=i*m+k;p=(a,b,lo+b,lo+a)
            f.append(p[::-1] if i==0 else p)
    return data(v,f)

def merge(P,weld=False):
    x=[];y=[];ids={}
    for A,B in P:
        q=[]
        for a in A:
            k=tuple(np.round(a,7))
            if not weld or k not in ids:ids[k]=len(x);x.append(a)
            q.append(ids[k])
        y.extend(tuple(q[i] for i in f) for f in B)
    return data(x,y)

def plain_button():
    n=64;a=np.arange(n)*math.tau/n+math.pi/4
    co=np.cos(a);si=np.sin(a);den=np.maximum(abs(co),abs(si))
    P=[]
    for side in (-1,1):
        x=side*3.95+(co/den)*3.95
        z=(si/den)*7.90
        d=np.minimum(1.,7.90/np.maximum(np.hypot(x,z),1.e-6))
        xx=x*d;zz=z*d
        seat=side*2.18
        m=[stack(.918*xx,np.full(n,-1.88),.918*zz),stack(seat+1.21*co,np.full(n,-1.88),1.21*si),
           stack(seat+1.02*co,np.full(n,-1.52),1.02*si),stack(seat+1.02*co,np.full(n,.92),1.02*si),
           stack(seat+1.20*co,np.full(n,1.20),1.20*si),
           stack(.957*xx,np.full(n,1.20),.957*zz)]
        F=[]
        for i in range(len(m)-1):
            for k in range(n):
                j=(k+1)%n
                F.append((i*n+k,i*n+j,(i+1)*n+j,(i+1)*n+k))
        P.append((np.concatenate(m),F))
        for i in range(n):
            j=(i+1)%n
            if abs(xx[i])<1.e-9 and abs(xx[j])<1.e-9:continue
            a=[np.array((f*xx[[i,j]],np.full(2,y),f*zz[[i,j]])).T
               for f,y in ((.918,-1.88),(.980,-1.62),(1.,-.97),(1.,.65),(.957,1.20))]
            P.append((np.concatenate(a),[(2*k+1,2*k,2*k+2,2*k+3) for k in range(len(a)-1)]))
    return merge(P,True)

def hardware():
    shape,f=plain_button()
    buttons=[];threads=[]
    for k,z in enumerate(BUTTON):
        x=center(z);y=front_at(x,z)-5.19
        p=shape+np.array((x,y,z))
        buttons.append((p,f))
        # Two tiny raised sewn thread bridges; do not alter the button's drill holes.
        v=np.array([(-2.18,-.56,0.),(-1.9,-1.84,.0),(0.,-2.19,.12),(2.,-1.95,0.),(2.18,-.44,0.)])
        threads.append(cord(v+np.array((x,y,z)),.51,N=7))
    return merge(buttons),merge(threads)

def design():
    body,H=torso()
    a,A,_=sleeve(H[0],-1);b,B,_=sleeve(H[1],1)
    neck,fold,E=neck_parts()
    P,p=pocket();btn,T=hardware()
    seams=[cord(E,1.04),cord(p[-1],1.15),cord(A[-1],1.05,True),cord(B[-1],1.05,True)]
    u=np.linspace(-1.,1.,202);z=np.zeros_like(u)
    seams.append(cord(outer(u,z),1.20))
    z=648.+7.3*np.cos(u*5)
    seams.append(cord(outer(u*.654,z)+np.array((0.,2.1,0.)),1.06))
    for side in (-1,1):
        e=p[:,0,:] if side<0 else p[:,-1,:]
        seams.append(cord(e+np.array((0.,-.59,0.)),.91))
    return [("01 / Soft shirttail torso, cut and wrapped","body",body),
            ("02 / Left set-in long sleeve","body",a),("03 / Right set-in long sleeve","body",b),
            ("04 / Sewn stand collar","tone",neck),("05 / Turn-down spread collar","tone",fold),
            ("06 / Left rolled open cuff","tone",wrists(A)),("07 / Right rolled open cuff","tone",wrists(B)),
            ("08 / Seven actually pierced button slots in placket","tone",placket()),
            ("09 / Open chest patch pocket","body",P),
            ("10 / Seven rounded pearl buttons with twin holes","shell",btn),
            ("11 / Cream thread fastenings","thread",T),
            ("12 / Hem, yoke, sleeve and pocket seams","stitch",merge(seams))]

MATS={
 "body":("01 Muted olive toasted flax Oxford",(.243,.199,.120),.86,.24),
 "tone":("02 Matching slightly warmer seam fabric",(.277,.219,.139),.81,.19),
 "shell":("03 Oat polished shell buttons",(.519,.388,.244),.39,.03),
 "thread":("04 Soft linen shirt button thread",(.310,.239,.149),.78,.08),
 "stitch":("05 Crisp muted moss edge thread",(.207,.160,.090),.88,.15),
}

def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def mat(n,c,r,s,kind):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1.);a.use_nodes=True
    z=a.node_tree.nodes;l=a.node_tree.links;p=z["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if kind not in ("body","tone"):return a
    u,v=np.meshgrid(np.arange(720)/720,np.arange(720)/720)
    rng=np.random.default_rng(230)
    lo=.08*np.sin(math.tau*(79*u+.14*np.sin(math.tau*3*v)))
    hi=.075*np.sin(math.tau*(83*v+.12*np.sin(math.tau*4*u)))
    slub=.014*np.cos(math.tau*(197*u+19*v))+.009*np.cos(math.tau*(203*v+17*u))
    ff=lo*hi*3.8+(lo+hi)*.37+.033*rng.normal(size=u.shape)+slub
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    t=z.new("ShaderNodeTexImage");t.image=img(n+" / original Oxford colour texture",color)
    l.new(t.outputs["Color"],p.inputs["Base Color"])
    uv=z.new("ShaderNodeTexCoord");f=z.new("ShaderNodeTexNoise");b=z.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=2860.;f.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.22;b.inputs["Distance"].default_value=.00013
    l.new(uv.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"])
    return a

def obj(n,g,m):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    q=a.uv_layers.new(name="Portable Oxford UV")
    U=stack((np.arctan2(v[:,0],v[:,1])+math.pi)/math.tau*4.38,v[:,2]/225.) if n.startswith("01") else stack((v[:,0]+450)/214.,v[:,2]/225.)
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    q.data.foreach_set("uv",np.ascontiguousarray(U[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o);return o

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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Ghost-draped Oxford-style button-front long-sleeve shirt."
    mats={k:mat(*p,k) for k,p in MATS.items()}
    for n,k,g in design():obj(n,g,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H230 BUILD COMPLETE",out,flush=True)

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
    scene=load(out,mode);parts=[o for o in scene.objects if o.type=="MESH"]
    assert len(parts)==len(scene.objects)==12
    q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and o.data.materials
        e=topology(v,f);z=vol(v,f)
        assert e==0 and z>0,(o.name,e,z)
        k=o.name[:2]
        if k in ("02","03"):assert 330000.<z<530000.,(o.name,z)
        q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def ray(o,p,d,l=1450.):
        h,_,_,t=o[1].ray_cast(p,d,l)
        return None if h is None else (tuple(float(x) for x in h),float(t))
    body=q["01"];placket=q["08"];buttons=q["10"]
    for side in (-1,1):
        for z in (551.3,600.72,657.2):
            # The garment's swept sleeve entry is oriented toward the forward
            # shoulder, so test its interior rather than the rear seam.
            for y in (-37.2,-18.3,.9):
                assert ray(body,(side*321.,y,z),(-side,0.,0.),185.) is None,(side,z,y)
        assert ray(body,(side*306.0,0.,431.6),(-side,0.,0.),185.)
    assert ray(body,(1.14,-3.1,792.3),(0,0,-1.),134.) is None
    pleats=[]
    for i,b in enumerate(BUTTON):
        x=center(b)
        for z in [b-5.17,b+.183,b+5.12]:
            assert ray(placket,(x+.12,-264.,z),(0,1,0)) is None,(i,z,"through placket")
            w=ray(placket,(x+5.87,-264.,z),(0,1,0))
            assert w
        for k in (-1,1):
            assert ray(buttons,(x+k*2.18,-264,b+.23),(0,1,0)) is None,(i,k)
        assert ray(buttons,(x+.09,-264,b+.239),(0,1,0)),(i,"bridge")
        pleats.append(b)
    # The real pocket has a free mouth; lower cloth is sewn into the shell.
    x=-124.2
    pockets=[]
    for z in (553.6,561.3,567.05):
        a=ray(q["09"],(x,-300,z),(0,1,0));b=ray(body,(x,-300,z),(0,1,0))
        assert a and b
        pockets.append(b[0][1]-a[0][1])
    assert 15.3<min(pockets)<20.5 and max(pockets)<23.4,pockets
    for z in (426.7,428.7,434.9):
        a=ray(q["09"],(x,264,z),(0,-1,0));b=ray(body,(x,-268,z),(0,1,0))
        assert a and b and .67<a[0][1]-b[0][1]<2.1,(z,a,b)
    _,entries=torso()
    cuff=[]
    for j,key in enumerate(("02","03")):
        end=np.array(END_L if j==0 else END_R)
        w=normalize(end-entries[j].mean(axis=0))
        E=normalize(np.array((0.,1.,0.))-w*w[1]);D=normalize(np.cross(w,E))
        for t in (np.arange(31)+.342)*math.tau/31:
            d=math.cos(t)*E+math.sin(t)*D
            assert ray(q[key],end+48*w+27.0*d,-w,92.) is None,(j,t)
            h=ray(q[key],end-5.0*w,d)
            assert h and 37.2<h[1]<63.,(j,t,h)
            cuff.append(h[1])
    dims=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 742.<dims[0]<809. and 274.<dims[1]<329. and 775.<dims[2]<816.,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,cloth_meshes=len(parts),
           relaxed_dims_mm=dims.tolist(),actual_armhole_through_rays=18,genuine_main_placket_slots=len(pleats),
           real_drilled_pearl_button_holes=len(pleats)*2,open_patch_pocket_gap_mm=[min(pockets),max(pockets)],
           actual_loose_cuff_probes=len(cuff),cuff_open_radius_mm=[min(cuff),max(cuff)],
           note="One classic collared button shirt (not wrap robe), editable ghost drape with no actor or underpinning.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H230 AUDIT PASS",raw,flush=True)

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
    for o in parts:o.location.z+=.008-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=mat("Studio only / smoked umber dressing area",(.018,.012,.016),.955,0.,"stage")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed Oxford",(-.819,-.907,.955),68,.443,1.142,(1.,.934,.866)),
        ("Fine rear rim",(.657,.553,.938),44,.263,.724,(1.,.891,.819)),
        ("Quiet neutral fill on the pearl buttons",(.528,-.719,.619),17,.461,.54,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.01,.459))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed Oxford studio record")
    o=bpy.data.objects.new("Washed Oxford studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="hero":
        o.location=(.385,-1.819,.844);aim(o,(0,-.011,.407));framed(o,parts,size)
    elif view=="back":
        o.location=(.397,1.822,.824);aim(o,(0,.00,.405));framed(o,parts,size)
    else:
        o.location=(-.255,-1.462,.771);aim(o,(-.026,-.040,.603));d.ortho_scale=.612
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.76
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H230 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back"),nargs="?")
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
