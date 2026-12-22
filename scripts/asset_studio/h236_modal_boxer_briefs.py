"""H236 Ember: original adult cotton/modal boxer briefs, garment only.
Functional references only; no vendor patterns, symbols, faces, or assets:
https://www.hanes.com/products/hanes-mens-comfort-flex-fit-ultra-soft-cotton-stretch-boxer-briefs-3-pack-cffbc3/cffbc3
https://www.calvinklein.us/en/underwear/men/multipacks/cotton-stretch-3-pack-boxer-brief/NB2616.html
Close short legs, actual gusset and sewn waist. A two-leaf offset fly has
a continuous channel but blocks both straight-on sightlines in its rest pose.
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

ASSET="H236";STEM="h236-ember-modal-boxer-briefs";M=.001
TAU=math.tau
ZP=np.array((152.,167.,186.,204.,224.,244.,263.,282.,297.,315.,330.))
XP=(216.8,225.1,227.4,222.2,215.6,210.2,200.3,194.3,189.7,185.2,181.5)
YP=(99.7,113.2,115.1,111.3,106.8,101.4,95.9,92.2,90.3,88.1,86.7)
OPEN=(-.444,.444,161.,290.)
COL=(-.466,.466,156.,294.)
RIM=(.103,.185,180.,264.)
WAIST=(295.,330.)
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

def upper(u,z,offset=0.):
    u,z=np.broadcast_arrays(u,z)
    k=S((z-152.)/178.)
    f=(1.-S((z-241.)/77.))
    natural=f*(2.62*np.sin(6.*u+z*.036)+.94*np.sin(11*u-.064*z))
    natural+=f*(1.41*np.cos(3.*u+.4)+1.49*np.sin(8*u+.075*z+.6))
    fz=1.-S((z-152.)/43.)
    zz=z+fz*(-14.90*np.cos(u)**2+1.42*(1.-np.cos(u)))
    zz+=k*(1.3*np.sin(3*u+.48)-1.51*np.cos(2*u+.16))
    X=(cubic(z,ZP,XP)+natural+offset)*np.sin(u)+1.52*np.sin(.013*z+.2)
    Y=-(cubic(z,ZP,YP)+natural*.78+offset)*np.cos(u)+2.7
    Y-=7.8*np.exp(-((z-208.)/45.)**2)*np.maximum(0.,np.cos(u))**7
    return stack(X,Y,zz)

def loop_bound(f):
    e={}
    for p in f:
        for a,b in zip(p,p[1:]+p[:1]):
            k=tuple(sorted((a,b)))
            if k in e:
                assert e[k]==(b,a),(a,b)
                del e[k]
            else:e[k]=(a,b)
    return e

def trunks():
    a0,a1,zb,zt=OPEN
    m=np.unique(np.r_[np.linspace(0.,math.pi,103),abs(a0),a1]);U=np.r_[-m[:0:-1],m[:-1]]
    n=len(U);mid=n//2
    Z=np.unique(np.r_[np.linspace(330.,152.,78),ZP,zb,zt])[::-1]
    u,z=np.meshgrid(U,Z);P=upper(u,z)
    V=P.reshape(-1,3).tolist();F=[]
    j=int(np.argmin(abs(Z-zt)));k=int(np.argmin(abs(Z-zb)))
    l=int(np.argmin(abs(U-a0)));r=int(np.argmin(abs(U-a1)))
    for h in range(len(Z)-1):
        block=rows(h*n,(h+1)*n,n)
        F.extend(q for i,q in enumerate(block) if not (j<=h<k and l<=i<r))
    # Exact continuous saddle, not intersecting cropped trouser tubes.
    start=(len(Z)-1)*n;v0=np.asarray(V)
    A=v0[start+mid];B=v0[start]
    t=np.linspace(0.,1.,47)[1:-1];tail=len(V)
    D=(1.-t[:,None])*A+t[:,None]*B
    D[:,0]=(1.-t)*A[0]+t*B[0];D[:,2]-=24.7*np.sin(math.pi*t)**1.62
    V.extend(D.tolist());bridge=list(range(tail,tail+len(D)))
    R=list(range(start+mid,start+n))+[start]+bridge[::-1]
    L=[start+mid]+bridge+list(range(start,start+mid))
    hems=[];seams=[]
    for s,i in ((1,R),(-1,L)):
        e=np.asarray([V[k] for k in i]);q=len(i)
        a=np.unwrap(np.arctan2((e[:,1]+2.8)/103.5,(e[:,0]-s*109.)/110.8))
        assert np.all(np.diff(a)>0.) and a[-1]<a[0]+TAU
        ZL=(0.,5.8,10.,18.5,26.7,37.,53.3,75.5,90.)
        wx=(83.,83.9,84.3,84.6,86.2,89.,94.5,100.8,102.2)
        wy=(61.1,61.7,62.7,65.8,69.3,73.9,80.3,87.4,91.7)
        aC=np.cos(a);aS=np.sin(a)
        def p(z,off=0.):
            T=z/90.0
            cx=s*(111.0+4.82*S(T))+0.83*(1.-T)
            cy=(-4.5 if s>0 else 7.57)*(1.-T)+2.11*np.sin(2.5*T+.31)
            n0=(1.03*np.sin(5*a+.128*z+.68*s)+.93*np.cos(8*a-.100*z+.41*s))*(.45+.55*np.sin(math.pi*T)**2)
            n0+=2.38*np.exp(-((z-23.)/13.)**2)*np.sin(11*a+.113*z+.55*s)
            n0+=.73*np.sin(3*a-.078*z+.452*s)
            zz=z+.94*np.cos(3*a+.31*s)*(1.-S(z/84.))+.49*np.sin(5*a)*np.sin(2.17*T)
            zz+= (1.-S(T))* (1.27 if s<0 else 0.)
            return stack(cx+(cubic(z,ZL,wx)+n0+off)*aC,cy+(cubic(z,ZL,wy)+.86*n0+off)*aS,zz)
        e0=p(90.);track=[]
        for f in np.linspace(0.,1.,31)[1:-1]:
            A=(1.-f)*e+f*e0
            A[:,0]+=s*5.0*np.sin(math.pi*f)
            m=len(V);V.extend(A.tolist())
            F.extend((i[j],m+j,m+(j+1)%q,i[(j+1)%q])for j in range(q))
            i=list(range(m,m+q));track.append(A)
        for z in np.unique(np.r_[np.linspace(0.,90.,49),ZL])[::-1]:
            P1=p(z);m=len(V);V.extend(P1.tolist())
            F.extend((i[j],m+j,m+(j+1)%q,i[(j+1)%q])for j in range(q))
            i=list(range(m,m+q));track.append(P1)
        ZR=np.array((14.60,13.49,12.48,10.21,7.83,5.88,3.65,1.81,.93,.31))
        DF=np.array((.63,1.05,1.43,1.65,1.72,1.75,1.58,1.36,.89,.19))
        RR=np.asarray([p(z,w) for z,w in zip(ZR,DF)])
        ff=[g for k in range(len(RR)-1) for g in rows(k*q,(k+1)*q,q)]
        hems.append(thick(RR.reshape((-1,3)),ff,1.78))
        track=np.array(track)
        # Shift the flatlock trace across to the actual side edge.
        ix=np.argmax(s*aC)
        R1=track[:,ix,:].copy();R1[:,0]+=s*.55
        TT=np.linspace(152.,292.,69)
        G=upper(np.full_like(TT,s*math.pi/2.),TT,.39)[::-1]
        seams.append(cord(np.concatenate((G,R1)),.72,N=7))
        seams.append(cord(p(11.9,1.39),.51,True,N=7))
    V=np.asarray(V)
    # Cotton-modal jersey thickens naturally in the gusset and seam margins.
    thick0=1.28+.35*(1.-S((V[:,2]-92.)/42.))*S((41.-abs(V[:,0]))/30.)
    body=thick(V,F,thick0)
    return body,concat(hems),seams

def flycoord(u,z,s):
    u,z=np.broadcast_arrays(u,z)
    delta=.043*np.sin(math.pi*np.clip((z-156.)/138.,0.,1.))
    delta*=.52+.48*np.cos((z-160.)*.044)
    delta*=S((.463-abs(u))/.101)
    U=u+delta
    widen=S((.461-abs(u))/.151)*S((z-157.)/23.)*S((293.-z)/24.)
    P=upper(U,z)
    P[...,1]+=-s*(.42+(9.45 if s>0 else 9.18)*widen)
    P[...,1]+=(.63 if s>0 else -.40)*widen*np.sin(7.1*u+.041*z)
    return P

def leaf(s):
    aa,bb,zb,zt=COL;h0,h1,b,t=RIM
    l,r=(h0,h1) if s>0 else(-h1,-h0)
    U=np.unique(np.r_[np.linspace(aa,bb,76),l,r,0.]);Z=np.unique(np.r_[np.linspace(zt,zb,81),b,t])[::-1]
    u,z=np.meshgrid(U,Z);P=flycoord(u,z,s);ny,nx=z.shape
    m=int(np.argmin(abs(U-l)));n=int(np.argmin(abs(U-r)))
    h=int(np.argmin(abs(Z-t)));k=int(np.argmin(abs(Z-b)))
    f=[(j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1) for j in range(ny-1) for i in range(nx-1)
       if not (h<=j<k and m<=i<n)]
    # The lining's centreline faces the wearer, so its positive offset is
    # away from the gap. Both face surfaces remain separate in the fly.
    if s<0:f=[p[::-1] for p in f]
    D=thick(P.reshape((-1,3)),f,1.16 if s>0 else .97)
    rim=np.asarray([P[j,i] for j,i in ([(h,i)for i in range(m,n+1)]+[(j,n)for j in range(h+1,k+1)]+
      [(k,i)for i in range(n-1,m-1,-1)]+[(j,m)for j in range(k-1,h,-1)])])
    trimmed=cord(rim+np.array((0.,-.19*s,0.)),.89 if s>0 else .69,True,N=9)
    edge=[]
    if s>0:
        z=np.linspace(161.,290.,117)
        for u in (-.433,.434):
            edge.append(cord(flycoord(np.full_like(z,u),z,s)+np.array((0.,-.66,0.)),1.00,N=9))
        a=np.linspace(-.413,.407,68)
        edge.append(cord(flycoord(a,np.full_like(a,164.),s)+np.array((0.,-.5,0.)),.72,N=8))
    return D,[trimmed]+edge

def elastic():
    u=np.linspace(-math.pi,math.pi,324,endpoint=False)
    Z=np.array((329.83,329.25,328.41,327.15,325.91,323.8,319.2,313.1,306.6,300.9,298.0,296.1,294.7))
    A=np.array((.42,1.04,1.84,2.38,2.51,2.49,2.44,2.38,2.36,2.39,2.33,1.37,.31))
    p=[]
    for z,a in zip(Z,A):
        q=.42*np.cos(83.*u+.4)+.19*np.sin(41*u-.45)
        p.append(upper(u,np.full_like(u,z),a+q*S(a/2.4)))
    p=np.asarray(p);n=len(u)
    f=[r for i in range(len(Z)-1) for r in rows(n*i,n*(i+1),n)]
    return thick(p.reshape((-1,3)),f,2.67)

def design():
    body,hems,S=trunks()
    A,T=leaf(1);B,U=leaf(-1)
    w=np.linspace(-math.pi,math.pi,284,endpoint=False)
    S.append(cord(upper(w,np.full_like(w,300.7),2.37),.612,True,N=8))
    return [('01 / Continuous short-leg jersey shell with woven gusset','body',body),
            ('02 / Rolled short stay-put hems','trim',hems),
            ('03 / Outer fly leaf with right actual aperture','panel',A),
            ('04 / Inner fly lining with opposite actual aperture','lining',B),
            ('05 / Brushed elastic waistband with narrow ribs','elastic',elastic()),
            ('06 / Flatlock seams and rolled edges around both fly openings','thread',concat(S+T+U))]

MATS={
 "body":("01 Cocoa oatmeal cotton-modal heather",(.253,.164,.117),.88,.23),
 "trim":("02 Slightly deeper knit hem and turned edges",(.218,.135,.096),.89,.23),
 "panel":("03 Woven soft cinnamon front flap",(.292,.184,.123),.87,.24),
 "lining":("04 Dark coffee-modal lining flap",(.143,.090,.072),.89,.18),
 "elastic":("05 Espresso ribbed waistband with no lettering",(.134,.071,.050),.85,.17),
 "thread":("06 Restrained warmer flatlock yarn",(.261,.157,.104),.88,.12),
}
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def modal(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    ru=(U*(55 if k!="elastic" else 46)+.072*np.sin(TAU*9*V))%1.
    rv=(V*57+.044*np.cos(TAU*13*U))%1.
    x=(2.*ru-1.);yz=.18+.69*(abs(x)**1.27)
    tip=abs(((rv-yz+.5)%1.)-.5)
    y1=np.exp(-(tip/.068)**2);y2=np.exp(-((tip-.073)/.092)**2)
    wrap=.108*y1-.038*y2+.041*np.sin(TAU*ru)*y1
    rng=np.random.default_rng(236+len(k))
    grain=rng.normal(0.,.018,size=U.shape)
    fleck=((np.cos(TAU*(12*V+17*U))+.81*np.cos(TAU*(21*U-4*V))+.53*np.sin(TAU*(31*U+12*V))))
    ff=wrap+grain+.039*fleck+.017*np.cos(TAU*(112*U+171*V))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    img0=d.new("ShaderNodeTexImage");img0.image=img(n+" / original brushed modal heather and elastic albedo",color)
    l.new(img0.outputs["Color"],p.inputs["Base Color"])
    b=d.new("ShaderNodeBump");b.inputs["Strength"].default_value=.228;b.inputs["Distance"].default_value=.000156
    f=d.new("ShaderNodeTexNoise");f.inputs["Scale"].default_value=3118.;f.inputs["Detail"].default_value=2.5
    tv=d.new("ShaderNodeTexCoord");l.new(tv.outputs["Object"],f.inputs["Vector"])
    l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,indices=None):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for p in materials:a.materials.append(p)
    if indices is not None:a.polygons.foreach_set("material_index",indices)
    u=a.uv_layers.new(name="Portable cotton-modal wale and gusset direction")
    az=(np.arctan2(v[:,0]-1.1,-v[:,1])+math.pi)/TAU
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    uv=stack(az[ids].copy(),v[ids,2]/134.)
    for p in a.polygons:
        I=slice(p.loop_start,p.loop_start+p.loop_total)
        if np.ptp(uv[I,0])>.5:uv[I,0]+=uv[I,0]<.5
    uv[:,0]*=4.93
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Cotton-modal everyday boxer briefs in a relaxed editorial garment-only drape; no mannequin or labels."
    mats={k:modal(*p,k) for k,p in MATS.items()}
    for n,k,g in design():
        o=obj(n,g,[mats[k]])
        if n.startswith("01"):o["construction"]="Real seamless saddle, true open leg hems and a two-leaf offset front channel."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H236 BUILD COMPLETE",out,flush=True)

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
    assert len(parts)==len(s.objects)==6
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.materials)==1 and o.data.uv_layers
        e=topology(v,f);V=vol(v,f)
        assert e==0 and V>0.,(o.name,e,V)
        if o.name.startswith("01"):assert 420000.<V<453000.,V
        Q[o.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==6
    def hit(k,p,d,m):
        p=np.asarray(p);d=np.asarray(d);t=0.;R=[]
        while t<m and len(R)<7:
            P,_,_,d0=Q[k][1].ray_cast(tuple(p+t*d),tuple(d),m-t)
            if P is None:break
            R.append(t+d0);t+=d0+.019
        return np.asarray(R)
    for x in (-79.31,-1.816,83.807):
        for y in (-43.66,1.829,43.23):
            for k in ("01","05"):
                r=hit(k,(x,y,367.7),(0.,0.,-1.),82.)
                assert not len(r),(x,y,k,r,"actual open waist")
    cuff=[]
    for sgn in (-1,1):
        yc=-3.9 if sgn>0 else 6.5
        for x in (83.04,103.54,131.16,157.31):
            for y in (-23.43,-1.129,19.38):
                for k in ("01","02"):
                    H=hit(k,(sgn*x,y,-19.7),(0.,0.,1.),111.)
                    assert not len(H),(sgn,x,y,k,H,"actual open hem")
        for a in (.229,1.47,2.51,3.67,4.82,5.71):
            P=(sgn*111.5,yc,7.53);d=(math.cos(a),math.sin(a),0.)
            b=hit("01",P,d,119.);h=hit("02",P,d,119.)
            assert len(b)==len(h)==2 and 57.3<b[0]<86.3 and 1.14<b[1]-b[0]<1.65,(sgn,a,b,h)
            assert 1.68<h[1]-h[0]<2.09 and .008<b[1]-h[0]<.43,(sgn,a,b,h,"sewn cloth overlap")
            cuff.append(float(h[1]-h[0]))
    thickness=[];free_depth=[];tested=0;recess=[]
    dirs=[np.zeros(3)]
    for I in range(3):
        for w in (-1.,1.):
            u=np.zeros(3);u[I]=w;dirs.append(2.62*u)
    for x in (-1.,1.):
        for y in (-1.,1.):
            for z in (-1.,1.):dirs.append(2.62*unit(np.array((x,y,z))))
    for z in (194.21,217.37,242.71,253.14):
        XR=flycoord(.145,z,1)[0];XL=flycoord(-.145,z,-1)[0]
        b=hit("03",(1.76,-184.,z),(0.,1.,0.),139.)
        h=hit("04",(1.76,-184.,z),(0.,1.,0.),139.)
        assert len(b)==len(h)==2 and 15.4<h[0]-b[1]<20.7,(z,b,h)
        thickness.append(float(h[0]-b[1]))
        Y=-184.+.5*(b[1]+h[0])
        u=np.array(((XR,-173.7,z),(XR,Y,z),(XL,Y,z),(XL,Y+28.2,z)))
        for off in dirs:
            for p,q in zip(u[:-1]+off,u[1:]+off):
                d=q-p;L=np.linalg.norm(d);d=d/L
                for k in Q:
                    H=hit(k,p,d,L)
                    assert not len(H),(z,off.tolist(),k,H,"continuous dogleg fly")
                tested+=1
        for x in (XR-2.6,XR+.18,XR+2.65):
            wall=hit("04",(x,-184.13,z),(0.,1.,0.),112.)
            assert len(wall)==2 and not len(hit("03",(x,-184.13,z),(0.,1.,0.),112.)),(z,x,wall)
            free_depth.append(float(wall[0]))
        for x in (XL-2.59,XL+.15,XL+2.63):
            wall=hit("03",(x,-184.13,z),(0.,1.,0.),112.)
            assert len(wall)==2 and not len(hit("04",(x,-184.13,z),(0.,1.,0.),112.)),(z,x,wall)
            recess.append(float(wall[0]))
    def W(a,z):
        return upper(a,z,2.412+.42*np.cos(83.*a+.4)+.19*np.sin(41*a-.45))
    waistband=[]
    for a in (np.arange(31)+.351)*TAU/31-math.pi:
        z=314.37
        R=W(a,z);E=W(a+.00021,z)-W(a-.00021,z);V=W(a,z+.051)-W(a,z-.051)
        N=unit(np.cross(E,V))
        h=hit("05",R+13.*N,-N,31.)
        assert len(h)==2 and 11.85<h[0]<14.15 and 2.08<h[1]-h[0]<3.23,(a,h,"elastic wall along local normal")
        waistband.append(float(h[1]-h[0]))
    rr=[]
    for a in (np.arange(332)+.317)*TAU/332:
        h=hit("05",(0.1,2.07,314.37),(math.cos(a),math.sin(a),0.),230.)
        assert len(h)==2,(a,h,"continuous elastic across its real section")
        rr.append(h[1])
    rr=np.asarray(rr);r=rr-sum(np.roll(rr,k) for k in range(-4,5))/9.
    r0=float(np.percentile(r,92)-np.percentile(r,8))
    assert .41<r0<1.46,r0
    D=np.ptp(np.concatenate([a[0] for a in Q.values()]),axis=0)
    assert 454.7<D[0]<462.3 and 246.3<D[1]<253.6 and 328.1<D[2]<338.,D
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=6,
           relaxed_dims_mm=D.tolist(),verified_open_waist_gauges=9,verified_open_leg_gauges=24,
           turned_hem_wall_mm=[min(cuff),max(cuff)],open_fly_leaf_apertures=2,
           offset_fly_channel_clearance_mm=[min(thickness),max(thickness)],
           continuous_dogleg_path_segment_checks=tested,gauge_radius_mm=2.62,
           blocked_straight_fly_sightlines=len(free_depth)+len(recess),actual_waist_rib_mm=r0,waistband_normal_thickness_mm=[min(waistband),max(waistband)],
           note="One everyday boxer brief. Two offset cloth leaves in a fixed sewn pose, no figure or anatomical mesh.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H236 AUDIT PASS",raw,flush=True)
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
    for o in parts:o.location.z+=.0062-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark blackberry-stained dressing stage")
    stage.diffuse_color=(.022,.019,.021,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed cotton-modal",(-.376,-.557,.544),24.5,.219,.469,(1.,.934,.866)),
        ("Fine rear rim",(.407,.367,.507),15.1,.158,.427,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.358,-.369,.210),5.1,.248,.269,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.014,.181))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed cotton-modal studio record")
    o=bpy.data.objects.new("Washed cotton-modal studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="fly":
        o.location=(.164,-.385,.312);aim(o,(.016,-.103,.224));d.ortho_scale=.154
    elif view=="inside":
        o.location=(.280,.390,.665);aim(o,(.006,.008,.228));d.ortho_scale=.527
    elif view=="hero":
        o.location=(.240,-.823,.437);aim(o,(0.,-.010,.167));framed(o,parts,size)
    elif view=="back":
        o.location=(-.206,.769,.414);aim(o,(0.,.013,.164));framed(o,parts,size)
    else:
        o.location=(.199,-.509,.394);aim(o,(.018,-.087,.244));d.ortho_scale=.331
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.62
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H236 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","inside","fly"),nargs="?")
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
