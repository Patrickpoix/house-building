"""H238 Fallow: original full-grain everyday belt with a real pin buckle.
Functional references only; no vendor shapes, marks or supplied geometry:
https://www.filson.com/products/1-1-4-bridle-leather-belt-brown-leather-1
https://www.popovleather.com/products/leather-belt
Cut and edge-burnished 32 mm leather, seven spaced real adjustment holes,
two functioning keepers and a pin physically threaded through the middle hole.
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

ASSET="H238";STEM="h238-fallow-bridle-leather-belt";M=.001;TAU=math.tau
PIN_X=-23.;PIN_Y=-126.;MID_Z=18.2
COILX=169.0;COILY=130.65;HALF=15.98
ACTIVE=np.array((14.80,-132.58,MID_Z))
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

def bez(A,B,C,D,n=128):
    P=np.linspace(0.,1.,n)[:,None]
    return (1.-P)**3*np.array(A)+3.*(1.-P)**2*P*np.array(B)+3.*(1.-P)*P*P*np.array(C)+P**3*np.array(D)

def make_spine():
    r=4.65;a=np.linspace(math.pi/2.,-math.pi/2.,137)
    wrap=stack(PIN_X+r*np.cos(a),PIN_Y+r*np.sin(a),np.full_like(a,MID_Z))
    ang0=-math.pi/2.-math.asin(52./COILX)
    angN=-TAU-math.pi/2.+math.asin(67./COILX)
    u=np.linspace(ang0,angN,1525)
    z=MID_Z+.96*(np.cos(u+.2)-np.cos(ang0+.2))+.61*np.sin(2*u+.18)
    loop=stack(COILX*np.cos(u),COILY*np.sin(u),z)
    p0=bez((-63.,-117.55,MID_Z),(-49.4,-121.22,MID_Z),(-33.1,-121.35,MID_Z),wrap[0])
    p1a=bez(wrap[-1],(-27.1,-130.65,MID_Z),(-30.33,-132.17,MID_Z),(-34.78,-132.16,MID_Z))
    p1b=bez(p1a[-1],(-40.33,-132.15,MID_Z),(-44.2,-126.41,loop[0,2]),loop[0])
    p1=np.concatenate((p1a,p1b[1:]))
    end1=np.array((29.10,-120.42,MID_Z))
    p2=bez(loop[-1],(59.8,-120.74,loop[-1,2]),(41.1,-120.52,MID_Z),end1)
    p3a=bez(end1,(28.05,-120.42,MID_Z),(26.27,-120.37,MID_Z),(24.50,-120.44,MID_Z))
    p3b=bez(p3a[-1],(20.03,-120.50,MID_Z),(19.36,-132.58,MID_Z),ACTIVE)
    p3=np.concatenate((p3a,p3b[1:]))
    p4=bez(ACTIVE,(6.18,-132.58,MID_Z),(-23.41,-136.48,MID_Z),(-38.51,-136.92,MID_Z))
    p5=bez(p4[-1],(-57.87,-136.04,MID_Z),(-80.9,-126.99,18.35),(-103.3,-112.11,18.47))
    p6=bez(p5[-1],(-124.6,-97.23,18.68),(-138.4,-86.46,18.41),(-151.2,-70.97,18.29))
    J=np.concatenate([p0,wrap[1:],p1[1:],loop[1:],p2[1:],p3[1:],p4[1:],p5[1:],p6[1:]])
    d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(J,axis=0),axis=1))]
    hit=int(np.argmin(np.linalg.norm(J-ACTIVE,axis=1)))
    c0=np.array((PIN_X+r,PIN_Y,MID_Z))
    rt=int(np.argmin(np.linalg.norm(J-c0,axis=1)))
    return J,d,float(d[hit]),float(d[rt])

SP,SS,LOCK,SLOT=make_spine()
END=float(SS[-1])
HOL=tuple(float(LOCK+x*24.7) for x in range(-3,4))
CUTS=[(h,2.81,2.37) for h in HOL]+[(SLOT,18.65,4.11)]

def frames(s):
    s=np.asarray(s)
    def at(t):
        t=np.clip(t,0.,END)
        return stack(*(np.interp(t,SS,SP[:,k]) for k in range(3)))
    O=at(s);d=at(s+.028)-at(s-.028)
    d[...,2]=0.
    T=unit(d)
    N=stack(-T[...,1],T[...,0],np.zeros_like(T[...,0]))
    return O,T,N

def place(s,w,d=0.):
    s,w,d=np.broadcast_arrays(s,w,d)
    P,T,N=frames(s)
    P+=N*d[...,None]
    P[...,2]+=w
    return P

def clean(sp,x,tol,locked):
    fixed=list(np.unique(np.asarray(locked,float)))
    add=[]
    for t in sorted(set(map(float,x))|set(map(float,sp))):
        if min(abs(t-q) for q in fixed)<tol:continue
        if not add or t-add[-1]>=tol:add.append(t)
    return np.asarray(sorted(fixed+add))

def sizes(s,w,d):
    frac=1.-S((END-s)/14.8)
    tip=(1.-.35*frac)
    base=1.-.19*(1.-S(s/8.9))
    W=w*tip*base
    SS2=s-(4.21*frac+2.32*(1.-S(s/8.9)))*np.clip((abs(w)/HALF)**2,0.,1.)*np.where(s>END*.5,1.,-1.)
    # Burnished edges are rounded on both sides.
    DD=d*(1.-.28*S((abs(w)-14.3)/1.68))
    return SS2,W,DD

def leather():
    eso=[0.,END,8.9,END-14.8]
    ew=[-HALF,HALF,-14.3,14.3,0.]
    for s,rx,ry in CUTS:
        eso.extend(s+rx*np.linspace(-1.48,1.48,29))
        eso.extend((s-rx,s+rx))
        ew.extend(ry*np.linspace(-1.38,1.38,23))
        ew.extend((-ry,ry))
    eso=np.clip(np.asarray(eso),0,END)

    wp=[-HALF,HALF,-14.3,14.3,0.]+[s*ry for h,rx,ry in CUTS for s in (-1,1)]
    lp=[0.,END]+[h+s*rx for h,rx,ry in CUTS for s in (-1,1)]
    w=clean(np.linspace(-HALF,HALF,38),ew,.036,wp)
    L=clean(np.linspace(0.,END,721),eso,.047,lp)
    a,b=np.meshgrid(L,w)
    x=a.copy();y=b.copy()
    for p,rx,ry in CUTS:
        dx=(a-p)/rx;dy=b/ry
        d=np.maximum(abs(dx),abs(dy));r=np.hypot(dx,dy)
        t=np.divide(d,r,out=np.ones_like(r),where=r>0)
        weight=1.-S((d-1.)/.512)
        # Map each perforation's rectangular grid window into a rounded
        # punch face. The wall is sewn/closed later around the real hole.
        g=1.+(t-1.)*weight
        x+=(g-1.)*dx*rx;y+=(g-1.)*dy*ry
    V=[]
    for sgn in (1.,-1.):
        SH,WH,HH=sizes(x,y,np.full_like(a,1.706*sgn))
        V.append(place(SH,WH,HH).reshape(-1,3))
    vl=len(L);vw=len(w);N=vl*vw
    lm=.5*(L[1:]+L[:-1]);wm=.5*(w[1:]+w[:-1])
    F=[];e={}
    for j in range(vw-1):
        for i in range(vl-1):
            if any(abs(lm[i]-s)<rx-1.e-8 and abs(wm[j])<ry-1.e-8 for s,rx,ry in CUTS):continue
            a=j*vl+i;g=(a,a+1,a+1+vl,a+vl)
            F.append(g)
            for k,l in zip(g,g[1:]+g[:1]):
                d=(min(k,l),max(k,l))
                if d in e:
                    assert e[d]==(l,k)
                    del e[d]
                else:e[d]=(k,l)
    n0=len(F)
    H=F+[tuple(x+N for x in r[::-1]) for r in F]
    H.extend((b,a,a+N,b+N) for a,b in e.values())
    J=np.concatenate(V);used=sorted({i for p in H for i in p})
    m={j:i for i,j in enumerate(used)}
    f=[tuple(m[k] for k in p) for p in H]
    uv=stack(x.ravel(),y.ravel());uv=np.concatenate((uv,uv))[used]
    uvs=uv/np.array((154.,38.5))
    ids=np.r_[np.zeros(n0,dtype=np.int32),np.ones(n0,dtype=np.int32),np.full(len(H)-2*n0,2,dtype=np.int32)]
    W0=np.tile(y.ravel(),2)
    m0=np.min(np.abs(W0[np.asarray(H[:2*n0])]),axis=1)>14.4
    ids[:2*n0][m0]=2
    return (*data(J[used],f),uvs),ids

def rounded(a,rx,rz,p=.39):
    co=np.cos(a);si=np.sin(a)
    return stack(rx*np.sign(co)*np.abs(co)**p,rz*np.sign(si)*np.abs(si)**p)

def buckle():
    a=(np.arange(144)+.262)*TAU/144.
    L=[]
    for rx,rz,y,w in ((34.40,22.6,-128.73,.39),(35.2,23.66,-127.97,.37),(35.62,24.0,-126.53,.34),
                       (35.48,23.76,-124.42,.35),(34.64,22.96,-123.20,.39),(29.1,19.15,-123.20,.29),
                       (28.53,18.54,-124.03,.28),(28.36,18.46,-125.44,.28),
                       (28.44,18.57,-127.72,.29),(29.21,19.35,-128.73,.29)):
        X=rounded(a,rx,rz,w)
        L.append(stack(X[:,0],np.full_like(a,y),X[:,1]+MID_Z))
    n=len(a)
    F=[p for i in range(len(L)) for p in rows(i*n,((i+1)%len(L))*n,n)]
    frame=data(np.concatenate(L),F)
    # Press-fitted actual crossbar, no decorative substitute for a hinge axis.
    n0=112;a=(np.arange(n0)+.127)*TAU/n0
    C=[stack(PIN_X+r*np.cos(a),PIN_Y+r*np.sin(a),np.full(n0,MID_Z+z))
        for z,r in ((-20.24,2.20),(-19.82,2.55),(-19.1,2.58),(19.1,2.58),(19.72,2.54),(20.24,2.20))]
    q=[p for i in range(len(C)-1) for p in rows(i*n0,(i+1)*n0,n0)]
    q.extend((tuple(range(n0)),tuple(range(len(C)*n0-1,len(C)*n0-n0-1,-1))))
    return frame,data(np.concatenate(C),q)

def tongue():
    a=(np.arange(96)+.372)*TAU/96
    L=[stack(PIN_X+r*np.cos(a),PIN_Y+r*np.sin(a),np.full_like(a,MID_Z+h))
       for h,r in ((-1.66,2.94),(-1.19,2.784),(1.19,2.784),(1.66,2.94),(1.66,4.19),
                   (1.41,4.51),(.686,4.71),(-.686,4.71),(-1.41,4.51),(-1.66,4.19))]
    n=len(a);F=[p for k in range(len(L))for p in rows(k*n,((k+1)%len(L))*n,n)]
    eye=data(np.concatenate(L),F)
    P=np.array([(-19.06,-125.78,MID_Z),(-14.87,-124.90,MID_Z),(-8.16,-123.82,MID_Z),
                (-1.03,-123.19,MID_Z), (6.54,-123.49,MID_Z),(11.14,-125.18,MID_Z),
                (13.39,-127.73,MID_Z),(14.27,-130.26,MID_Z),(14.78,-132.54,MID_Z),
                (15.21,-134.75,MID_Z),(16.58,-136.25,MID_Z),(19.79,-136.41,MID_Z),
                (24.39,-134.63,MID_Z),(29.32,-131.31,MID_Z),(32.39,-129.91,MID_Z)])
    seg=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    z=np.linspace(0.,seg[-1],238)
    V=stack(*(cubic(z,seg,P[:,i])for i in range(3)))
    return eye,cord(V,1.131,N=14)

def keepers():
    rings=[]
    a=(np.arange(88)+.194)*TAU/88
    for Xr,Yr,wide,high,angle in ((-44.8,-128.19,12.61,18.73,-.202),(-99.4,-110.55,8.67,18.51,-.594)):
        D=np.array((math.cos(angle),math.sin(angle),0.))
        N=np.array((-math.sin(angle),math.cos(angle),0.))
        R=np.array((Xr,Yr,MID_Z+.11))
        J=[]
        for rw,rh,x in ((wide,high,-5.44),(wide-.24,high-.21,-4.7),(wide-.24,high-.21,4.7),
                         (wide,high,5.44),(wide+2.08,high+2.02,5.44),(wide+2.37,high+2.25,4.61),
                         (wide+2.40,high+2.23,-4.59),(wide+2.08,high+2.02,-5.44)):
            Q=rounded(a,rw,rh,.244)
            J.append(R+x*D+Q[:,0,None]*N+stack(0.,0.,Q[:,1]))
        n=len(a);f=[p for k in range(len(J))for p in rows(k*n,((k+1)%len(J))*n,n)]
        rings.append(data(np.concatenate(J),f))
    return concat(rings)

def sewing():
    pieces=[]
    for s in np.arange(2.31,END-3.1,4.36):
        u=np.linspace(s-.91,s+.92,6);width=HALF-1.72
        for q in (-1,1):
            w=np.full_like(u,q*width)+.14*np.sin((u-s)*1.47+q*s*.12)
            H,Y,R=sizes(u,w,np.full_like(u,1.686))
            X=place(H,Y,R)
            # Ends dip back into the leather for a real saddle stitch, not
            # floating coloured dashes.
            _,_,n=frames(H)
            X+=n*(.384*np.sin(np.linspace(0.,math.pi,6))-.106)[:,None]
            pieces.append(cord(X,.235,N=7))
    return concat(pieces)

def design():
    sk,ids=leather();F,B=buckle();P,T=tongue()
    return [("01 / Full-grain strap, seven punches and folded hinge slot","leather",sk,ids),
            ("02 / Soft-corner forged buckle frame","brass",F,None),
            ("03 / Press-fit steel-brass hinge bar","pin",B,None),
            ("04 / Hinged pin eye and seated shaped tongue","brass",concat((P,T)),None),
            ("05 / Two burnished tail keeper loops","keeper",keepers(),None),
            ("06 / Warm saddle stitches actually seated in leather","thread",sewing(),None)]

MATS={
 "leather":("01 Fallow warm pecan bridle grain",(.316,.153,.073),.66,.10),
 "lining":("02 Oiled buff reverse face",(.225,.118,.067),.83,.15),
 "edge":("03 Espresso hand-burnished edge and holes",(.119,.056,.030),.76,.08),
 "keeper":("04 Rich warm chocolate burnished keepers",(.209,.094,.042),.71,.12),
 "brass":("05 Soft aged satin brass",(.419,.248,.123),.35,.00),
 "pin":("06 Deeper antique bronze hinge pin",(.273,.174,.092),.43,.00),
 "thread":("07 Warm clay-linen saddle stitch",(.399,.218,.113),.86,.17),
}
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def leather_mat(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if k in ("brass","pin"):
        p.inputs["Metallic"].default_value=.86
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(238+len(k))
    low=.045*np.cos(TAU*(11.*U+3.0*V))+.027*np.sin(TAU*(19.*V-.19*np.sin(TAU*7.*U)))
    fine=np.sin(TAU*(119.*U+87.*V+.196*np.sin(TAU*(31.*U-18.*V))))**2
    pores=np.cos(TAU*(137.*U-147.*V-.19*np.sin(TAU*(41.*V+19.*U))))**2
    ff=low+.068*fine-.072*pores+.027*rng.standard_normal(U.shape)
    ff+=.010*np.cos(TAU*(223.*U+52.*V))
    c=np.asarray(c);I=img(n+" / original fine pebbled grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=2560.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.24 if k!="lining" else .17
    bump.inputs["Distance"].default_value=.000162
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+170.)/141.,(v[:,2]+7.2)/39.4)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Length and width of leather cut before bending")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Fully fastened upright oval using the centre adjustment hole, without displays, inscriptions or props."
    mats={k:leather_mat(*p,k) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["lining"],mats["edge"]] if k=="leather" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="leather":o["construction"]="One full-grain cut strip, real seven holes and separate hinged buckle geometry."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H238 BUILD COMPLETE",out,flush=True)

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


def genus(v,f):
    keys={};ids=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in keys:keys[k]=len(keys)
        ids.append(keys[k])
    e=set()
    for a in f:
        q=[ids[i] for i in a]
        e.update(tuple(sorted((x,y))) for x,y in zip(q,q[1:]+q[:1]))
    return len(keys)-len(e)+len(f)

def audit(out,mode):
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(s.objects)==6
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        k=o.name[:2]
        assert np.isfinite(v).all() and o.data.uv_layers and len(o.data.materials)==(3 if k=="01" else 1)
        t=topology(v,f);V=vol(v,f)
        assert t==0 and V>0.,(k,t,V)
        if k=="01":
            assert genus(v,f)==-14 and 114000.<V<130000.,(genus(v,f),V)
        if k in ("02","05"):assert genus(v,f)==0,(k,genus(v,f))
        Q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==6
    def hits(k,p,d,m):
        p=np.asarray(p);d=np.asarray(d);R=[];t=0.
        while t<m and len(R)<10:
            H,_,_,L=Q[k][1].ray_cast(tuple(p+t*d),tuple(d),m-t)
            if H is None:break
            R.append(t+L);t+=L+.019
        return np.asarray(R)
    W=[];T0=[]
    for s0 in (18.7,133.47,327.82,545.61,734.31,1083.54):
        C,T,N=frames(s0)
        q=hits("01",C+2.79*N,-N,5.58)
        assert len(q)==2 and 3.31<q[1]-q[0]<3.52,(s0,q)
        hi=hits("01",C+N*.25+np.array((0.,0.,25.)),(0.,0.,-1.),14.)
        lo=hits("01",C+N*.25+np.array((0.,0.,-25.)),(0.,0.,1.),14.)
        assert len(hi)==len(lo)==1 and 31.0<50.-hi[0]-lo[0]<32.07,(s0,hi,lo)
        W.append(float(50.-hi[0]-lo[0]));T0.append(float(q[1]-q[0]))
    diam=[]
    holes=0
    for i,s0 in enumerate(HOL):
        C,T,N=frames(s0)
        for y,dz in ((0.,.172),(.703,.631),(-.709,-.519),(.415,-.933),(-.241,.967)):
            c=C+y*T+np.array((0.,0.,dz))
            h=hits("01",c+6.7*N,-N,9.17)
            assert not len(h),(i,dz,h,"physical adjustment hole")
            holes+=1
        P=hits("01",C+6.7*N+np.array((0.,0.,2.763)),-N,9.17)
        assert len(P)==2,(i,P,"real leather hole edge")
        for ds,w,lo,hi in ((1.,0.,2.68,2.99),(-1.,0.,2.68,2.99),(0.,1.,2.30,2.45),(0.,-1.,2.30,2.45)):
            # Follow the exact curved leather coordinate; a line tangent to
            # the sharply bent active-hole wall can leave the material itself.
            def open_at(t0):
                V,_,B=frames(s0+ds*t0)
                return not len(hits("01",V+2.86*B+np.array((0.,0.,w*t0)),-B,5.72))
            assert open_at(lo) and not open_at(hi),(i,ds,w,lo,hi)
            for _ in range(13):
                m0=.5*(lo+hi)
                if open_at(m0):lo=m0
                else:hi=m0
            diam.append(float(lo+hi))
    C,T,N=frames(LOCK)
    p=C+7.1*N+np.array((0.,0.,.152))
    b=hits("04",p,-N,15.0)
    assert len(b)==2 and 3.1<b[0]<4.16 and 11.2<b[1]<13.3,(b,"pin physically passes through the middle hole")
    hinge=[]
    for a in (1.08,2.357,4.174,5.124):
        O=(PIN_X,PIN_Y,MID_Z+.076);D=(math.cos(a),math.sin(a),0.)
        g=hits("03",O,D,10.3);h=hits("04",O,D,10.3)
        assert len(g)==1 and len(h)>=2 and .179<h[0]-g[0]<.235,(a,g,h,"true hinge eye across press-fit axle")
        hinge.append(float(h[0]-g[0]))
    P,T,N=frames(SLOT)
    for z in (-2.13,.233,2.09):
        h=hits("01",P+6.72*N+np.array((0.,0.,z)),-N,9.0)
        assert not len(h),(z,h,"hinge window through folded bridle leather")
    fit0=[]
    for x,z in ((-34.17,8.48),(-33.21,28.71),(-31.13,10.64),
                (32.47,28.79),(29.87,12.94),(33.91,8.72)):
        p=(x,-151.11,z);d=(0.,1.,0.)
        frame=hits("02",p,d,46.0);belt=hits("01",p,d,46.0)
        assert len(frame)==2 and len(belt)>=2 and len(belt)%2==0,(x,z,frame,belt)
        for a,b in zip(belt[::2],belt[1::2]):
            assert not max(a,frame[0])<min(b,frame[1]),(x,z,frame,belt,"frame clear of leather path")
        h=min(min(abs(a-b) for b in frame) for a in belt)
        assert .12<h<4.3,(x,z,h)
        fit0.append(float(h))
    retain=[]
    for x,y,a in ((-44.8,-128.19,-.202),(-99.4,-110.55,-.594)):
        C=np.array((x,y,MID_Z+.11))
        E=np.array((math.cos(a),math.sin(a),0.))
        N=np.array((-math.sin(a),math.cos(a),0.))
        for z in (-9.31,.31,9.04):
            for u in (-1.447,1.225):
                p=C+u*E-23.3*N+np.array((0.,0.,z))
                F=hits("05",p,N,46.7);H=hits("01",p,N,46.4)
                assert len(F)==4 and len(H)==(6 if x>-70. else 4),(x,z,u,F,H)
                g=np.array((H[0]-F[1],F[2]-H[-1]))
                assert .22<min(g)<6.8 and max(g)<8.1,(x,z,u,g,"true keeper passage sleeve in its actual local plane")
                retain.extend(g.tolist())
    dim=np.ptp(np.concatenate([a[0] for a in Q.values()]),axis=0)
    assert 340.1<dim[0]<345.7 and 268.<dim[1]<279. and 47.3<dim[2]<49.2,dim
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=len(parts),
           dressed_oval_dims_mm=dim.tolist(),uncurved_leather_length_mm=END,
           physical_belt_width_mm=[min(W),max(W)],physical_leather_thickness_mm=[min(T0),max(T0)],
           actual_adjustment_holes=7,actual_adjustment_punch_gauges=holes,
           adjustment_diameter_mm=[min(diam),max(diam)],adjustment_pitch_mm=24.7,actual_engaged_hole=4,
           real_hinge_radial_clearance_mm=[min(hinge),max(hinge)],actual_buckle_rail_clearance_mm=[min(fit0),max(fit0)],
           loaded_tail_keeper_clearance_mm=[min(retain),max(retain)],
           note="One wearable leather belt as an editorial oval in a fixed, mechanically threaded pose; no model or props.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H238 AUDIT PASS",raw,flush=True)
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
    for o in parts:o.location.z+=.00041-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / warm charcoal felt on a dressing surface")
    stage.diffuse_color=(.024,.020,.021,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed bridle leather",(-.228,-.374,.282),8.35,.165,.343,(1.,.934,.866)),
        ("Fine rear rim",(.253,.263,.310),7.75,.133,.304,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.243,-.251,.095),2.75,.188,.166,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.038,.028))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed coated ripstop studio record")
    o=bpy.data.objects.new("Washed coated ripstop studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="keeper":
        o.location=(-.260,-.331,.113);aim(o,(-.064,-.129,.025-z));d.ortho_scale=.148
    elif view=="holes":
        o.location=(.127,-.437,.111);aim(o,(.002,-.125,.026-z));d.ortho_scale=.263
    elif view=="hero":
        o.location=(.281,-.541,.375);aim(o,(0.,-.008,.025-z));framed(o,parts,size)
    elif view=="back":
        o.location=(-.233,.473,.328);aim(o,(0.,.014,.025-z));framed(o,parts,size)
    else:
        o.location=(.108,-.385,.123);aim(o,(.010,-.123,.024-z));d.ortho_scale=.162
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.46
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H238 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","holes","keeper"),nargs="?")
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
