"""H233 Hearth: original everyday merino crew socks, one matched pair.
Functional references only, not source assets, gauges, design or artwork:
https://darntough.com/products/mens-merino-wool-the-standard-crew-no-cushion-lightweight-lifestyle-socks
https://bombas.com/pages/are-bombas-worth-it
Matched anatomically mirrored feet, real open ribbed cuffs, contoured heels
and reinforced closed toes; no wearer, stand, labels or add-on props.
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
ASSET="H233";STEM="h233-hearth-merino-crew-sock-pair";M=.001;TAU=math.tau
CUT=(-1.012,1.012,-63.,40.)
YP=np.array((-240.,-238.,-233.,-226.,-217.,-200.,-176.,-147.,-111.,-79.,-56.,-32.,-10.,13.,29.,40.,47.,53.,56.,58.))
W=(5.,12.,22.,31.,39.,45.,48.,45.,42.,40.,38.5,37.4,37.8,40.4,39.5,36.,31.,24.,17.,8.)
TOP=(26.,30.,34.,36.7,39.,45.,50.5,55.4,61.5,69.,80.,90.,101.,106.,97.,82.,69.,55.,47.,40.)
SOLE=(23.,19.,14.,9.,5.,3.,3.6,5.,8.,9.5,7.4,4.5,2.,.9,1.8,3.3,6.9,10.7,15.,24.)
LAYOUT={-1:(-.116,(-70.,18.,0.)),1:(.094,(70.,-17.,0.))}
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


def foot(a,y):
    a,y=np.broadcast_arrays(a,y)
    edge=1.-.29*(1.-S((y-CUT[2])/24.))*np.exp(-(a/1.55)**6)
    edge-=.27*S((y-CUT[3]+23.)/23.)*np.exp(-(a/1.55)**6)
    theta=a*edge
    w=cubic(y,YP,W)
    t=cubic(y,YP,TOP);b=cubic(y,YP,SOLE)
    fac=(.5+.5*np.cos(theta))**1.17
    toe=1.-S((y+240.)/92.);heel=S((y+4.)/60.)
    mid=4.78*toe-2.12*heel
    thread=(.84*np.cos(6.*theta+.093*y)+.41*np.cos(10.*theta-.081*y))
    thread*=S((y+240.)/17.)*S((58.-y)/14.)
    x=mid+(w+thread)*np.sin(theta)*(1.+.048*np.cos(theta))
    x+=1.33*toe*np.sin(2.*theta+.57)*np.sin(theta)**2
    Y=y-3.48*toe*np.sin(theta)*S((y+240.)/19.)
    Z=b+(t-b)*fac+.69*thread
    return stack(x,Y,Z)

def solid(V,Q,F):
    used=sorted({i for f in F for i in f});fac={i:k for k,i in enumerate(used)}
    v=np.asarray(V,float)[used];q=np.asarray(Q,float)[used]
    f=[tuple(fac[i] for i in p) for p in F]
    n=len(used);bound={}
    for p in f:
        for i,j in zip(p,p[1:]+p[:1]):
            key=tuple(sorted((i,j)))
            if key not in bound:bound[key]=(i,j)
            else:
                assert bound[key]==(j,i)
                del bound[key]
    qf=f+[tuple(i+n for i in p[::-1]) for p in f]
    qf.extend((j,i,i+n,j+n) for i,j in bound.values())
    return data(np.concatenate((v,q)),qf)

def clean(line,extra,eps=.19):
    line=np.array([x for x in line if min(abs(x-extra))>eps])
    return np.unique(np.r_[line,extra])

def knit():
    lo,hi,b,t=CUT
    U=clean(np.linspace(-math.pi,math.pi,197,endpoint=False),np.array((lo,hi)),.0062)
    Y=clean(np.linspace(-240.,58.,164),np.unique(np.r_[YP,b,t]))[::-1]
    a,y=np.meshgrid(U,Y);P=foot(a,y);V=P.reshape(-1,3).tolist();F=[]
    toe=1.-S((y+240.)/92.);heel=S((y+4.)/60.)
    Cx=4.78*toe-2.12*heel
    T=cubic(y,YP,TOP);B=cubic(y,YP,SOLE)
    C=(B+T)*.5;w=cubic(y,YP,W)
    ex=.78+.74*S((y+241.)/23.)+.66*S((y-11.)/38.)*S((60.-y)/10.)
    ez=.82+.76*S((y+241.)/31.)+.72*(1.-S((P[:,:,2]-7.)/27.))*S((y+240.)/32.)
    ez=np.minimum(ez,.45*(T-B))
    A=stack(Cx+(P[:,:,0]-Cx)*(1.-ex/w),
            P[:,:,1]+1.20*(1.-S((y+240.)/14.))-1.22*S((y-45.)/13.),
            C+(P[:,:,2]-C)*(1.-ez/(.5*(T-B))))
    Q=A.reshape(-1,3).tolist()
    ny,nx=a.shape
    a0=int(np.argmin(abs(U-lo)));a1=int(np.argmin(abs(U-hi)))
    j0=int(np.argmin(abs(Y-t)));j1=int(np.argmin(abs(Y-b)))
    for j in range(ny-1):
        for i in range(nx):
            k=j*nx+i;r=j*nx+(i+1)%nx
            if j0<=j<j1 and a0<=i<a1:continue
            F.append((k,k+nx,r+nx,r))
    n=(ny-1)*nx
    h=len(V);V.append((-1.7,59.95,32.13));Q.append((-1.7,58.65,32.13))
    F.extend((i,(i+1)%nx,h) for i in range(nx))
    g=len(V);V.append((4.61,-241.55,24.31));Q.append((4.61,-240.11,24.31))
    F.extend((n+(i+1)%nx,n+i,g) for i in range(nx))
    I=([j0*nx+i for i in range(a1,a0-1,-1)]+[j*nx+a0 for j in range(j0+1,j1+1)]+
       [j1*nx+i for i in range(a0+1,a1+1)]+[j*nx+a1 for j in range(j1-1,j0,-1)])
    A=np.asarray([V[i] for i in I]);H=np.asarray([Q[i] for i in I]);N=len(A)
    C=np.array((0.,-13.1,0.))
    R=A-C;R[:,2]=0.
    rr=unit(R)
    B=np.unwrap(np.arctan2(R[:,1],R[:,0]))
    direction=1. if np.sum(np.diff(B))>0 else -1.
    steps=np.linalg.norm(np.roll(A,-1,axis=0)-A,axis=1)
    ideal=B[0]+direction*TAU*np.r_[0.,np.cumsum(steps[:-1])]/steps.sum()
    # First ring inherits the native aperture order; further up, distribute
    # stitches by arclength to prevent cramped columns at the heel corners.
    B=.64*B+.36*ideal
    assert np.min(direction*np.diff(B))>0. and abs(B[-1]-B[0])<TAU
    ca=np.cos(B);sa=np.sin(B)
    # The heel is knitted into the same surface; no stacked bootie/calf shells.
    for v in (np.arange(1,27)/26.):
        s=S(v);T=stack(36.7*ca+.43,33.1*sa-.912,np.full(N,139.))
        P=A+(T-A)*s
        P[:,0:2]-=5.4*np.sin(math.pi*v)*(1.-v)*rr[:,0:2]
        P[:,2]=(1.-v)*A[:,2]+v*139.+2.2*np.sin(math.pi*v)*np.sin(B+.47)
        inner=H+(T-H)*s
        inner[:,0:2]-=5.4*np.sin(math.pi*v)*(1.-v)*rr[:,0:2]
        inner[:,0]-=1.56*s*ca;inner[:,1]-=1.56*s*sa
        inner[:,2]=(1.-v)*H[:,2]+v*139.+2.2*np.sin(math.pi*v)*np.sin(B+.47)
        k=len(V);V.extend(P.tolist());Q.extend(inner.tolist())
        F.extend((I[i],I[(i+1)%N],k+(i+1)%N,k+i) for i in range(N))
        I=list(range(k,k+N))
    Z=clean(np.linspace(139.,252.5,77),np.array([173.,188.1,197.8,198.9,202.1,208.7,246.5,250.9]))[1:]
    L=np.array((139.,155.,174.,193.,201.,224.,242.,248.,251.,252.5))
    GX=(36.7,37.5,39.2,42.5,43.9,44.,43.55,43.3,42.9,42.1)
    GY=(33.1,34.9,36.1,38.7,40.8,41.2,40.7,40.5,40.,39.1)
    for z in Z:
        t=(z-139.)/(252.5-139.);ss=S(t)
        ripple=S((z-187.8)/14.6)*(.91*np.cos(31*B+.41)+.34*np.cos(62*B+.81))
        ripple*=1.-.36*S((z-249.)/3.5)
        shape=1.28*ss*np.sin(4.*B+.032*z)+.95*ss*np.cos(7.*B-.016*z)
        rX=cubic(z,L,GX)+ripple+shape;rY=cubic(z,L,GY)+.84*ripple+.76*shape
        P=stack((rX*ca)+.43+3.23*ss, rY*sa-.912-4.36*ss,
                z+ss*(2.1*np.sin(3.*B+.16)+.75*np.cos(6.*B+.89)))
        stock=1.56+.59*S((z-190.)/48.)
        H=P-stack(stock*ca,stock*sa,.23*S((z-249.4)/3.1))
        k=len(V);V.extend(P.tolist());Q.extend(H.tolist())
        F.extend((I[i],I[(i+1)%N],k+(i+1)%N,k+i) for i in range(N))
        I=list(range(k,k+N))
    return solid(V,Q,F)

def transform(v,side):
    a,t=LAYOUT[side];Co=math.cos(a);Si=math.sin(a)
    R=np.array(((Co,-Si,0.),(Si,Co,0.),(0.,0.,1.)))
    w=np.array(v)*np.array((-side,1.,1.));return w@R.T+np.asarray(t)

def inverse(v,side):
    a,t=LAYOUT[side];Co=math.cos(a);Si=math.sin(a)
    R=np.array(((Co,-Si,0.),(Si,Co,0.),(0.,0.,1.)))
    return ((np.asarray(v)-np.asarray(t))@R)*np.array((-side,1.,1.))

def fold_roles(v,F):
    # Pattern boundaries align to fine wale/pick positions, not box colours on
    # disconnected pieces. Heel crescent follows the real shaped rear cup.
    ids=np.zeros(len(F),dtype=np.int32)
    v=np.asarray(v)
    for n in (3,4):
        ii=np.array([i for i,p in enumerate(F) if len(p)==n])
        p=v[np.array([F[j] for j in ii])].mean(axis=1)
        x,y,z=p.T
        toe=y<-204.+.158*x-1.8*np.cos(.092*x)
        heel=(y>22.0+.248*(z-29.)+.0027*x*x)&(z<84.6-.012*x*x)
        sole=(z<14.6)&(y>-167.)&(y<19.)
        c=np.zeros(len(p),dtype=np.int32)
        c[sole]=2;c[toe|heel]=1
        c[z>207.1]=3
        stripe=((z>198.02)&(z<202.04))|((z>208.9)&(z<210.66))
        c[stripe]=4
        ids[ii]=c
    return ids

MATS=(
 ("01 Oat and honey heather merino stockinette",(.353,.216,.137),.88,.20),
 ("02 Reinforced roast chestnut wool toe and heel",(.231,.089,.054),.90,.23),
 ("03 Dense oatmeal and cocoa underfoot cushion",(.253,.143,.090),.92,.17),
 ("04 Stay-up cinnamon rib cuff",(.265,.116,.074),.86,.24),
 ("05 Thread-dyed caramel contrast rows",(.412,.234,.125),.85,.20),
)
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def knit_mat(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    ru=(U*(44 if k!=3 else 39)+.072*np.sin(TAU*9*V))%1.
    rv=(V*62+.044*np.cos(TAU*13*U))%1.
    x=(2.*ru-1.);yz=.18+.69*(abs(x)**1.27)
    tip=abs(((rv-yz+.5)%1.)-.5)
    y1=np.exp(-(tip/.068)**2);y2=np.exp(-((tip-.073)/.092)**2)
    wrap=.151*y1-.051*y2+.056*np.sin(TAU*ru)*y1
    rng=np.random.default_rng(233+k)
    grain=rng.normal(0.,.023,size=U.shape)
    fleck=((np.cos(TAU*(12*V+17*U))+.81*np.cos(TAU*(21*U-4*V))+.53*np.sin(TAU*(31*U+12*V))))
    ff=wrap+grain+.039*fleck+.017*np.cos(TAU*(112*U+171*V))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    img0=d.new("ShaderNodeTexImage");img0.image=img(n+" / original merino wale albedo",color)
    l.new(img0.outputs["Color"],p.inputs["Base Color"])
    b=d.new("ShaderNodeBump");b.inputs["Strength"].default_value=.245;b.inputs["Distance"].default_value=.000187
    f=d.new("ShaderNodeTexNoise");f.inputs["Scale"].default_value=3118.;f.inputs["Detail"].default_value=2.5
    tv=d.new("ShaderNodeTexCoord");l.new(tv.outputs["Object"],f.inputs["Vector"])
    l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,side,g,materials):
    v,F=g
    ids=fold_roles(v,F)
    f=F if side<0 else [q[::-1] for q in F]
    a=bpy.data.meshes.new(n);a.from_pydata((transform(v,side)*M).tolist(),[],f);a.update()
    for p in materials:a.materials.append(p)
    a.polygons.foreach_set("material_index",ids)
    u=a.uv_layers.new(name="Wale direction, lower foot and rising cuff")
    A=stack((np.arctan2(v[:,0]-.9,v[:,1]+3.0)+math.pi)/TAU,(v[:,2]+14.)/97.)
    yy=np.clip(v[:,1],YP[0],YP[-1]);mx=4.78*(1.-S((yy+240.)/92.))-2.12*S((yy+4.)/60.)
    z0=.5*(cubic(yy,YP,TOP)+cubic(yy,YP,SOLE))
    B=stack((np.arctan2(v[:,0]-mx,v[:,2]-z0)+math.pi)/TAU,(yy+247.)/92.)
    ff=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ff)
    Q=np.zeros((len(ff),2))
    for p in a.polygons:
        sl=slice(p.loop_start,p.loop_start+p.loop_total);ix=ff[sl]
        q=A if np.mean(v[ix,2])>93.2 else B
        q=q[ix].copy()
        if np.ptp(q[:,0])>.5:q[:,0]+=q[:,0]<.5
        q[:,0]*=2.80 if np.mean(v[ix,2])>93.2 else 2.68
        Q[sl]=q
    u.data.foreach_set("uv",np.ascontiguousarray(Q,dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    o["pose"]="Relaxed upright display. Toe reinforced; cuff is a real open fabric aperture."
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="One coordinated matched pair of anatomical merino socks on a ghost form; no wearer or support."
    mats=[knit_mat(*p,k) for k,p in enumerate(MATS)]
    g=knit()
    obj("01 / Left, relaxed shaped merino crew and hollow cuff",-1,g,mats)
    obj("02 / Right, relaxed shaped merino crew and hollow cuff",1,g,mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H233 BUILD COMPLETE",out,flush=True)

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
    assert len(parts)==len(s.objects)==2
    world=[];radii=[];rib=[];toes=[];heels=[];sole=[];thickwall=[]
    for o in parts:
        local=o.name.startswith("01")
        assert local or o.name.startswith("02")
        side=-1 if local else 1
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.materials)==5 and o.data.uv_layers,(o.name,len(o.data.materials))
        world.append(v)
        B=topology(v,f);vol0=vol(v,f)
        assert B==0 and 167000.<vol0<187000.,(o.name,B,vol0)
        V=inverse(v,side);dim=np.ptp(V,axis=0)
        assert 96.<dim[0]<100.8 and 300.7<dim[1]<302.2 and 251.<dim[2]<256.2,(side,dim)
        tree=BVHTree.FromPolygons(v.tolist(),f,all_triangles=False)
        def hits(p,d,l=100.):
            q=transform(np.asarray(p),side);dv=transform(np.asarray(d),side)-transform(np.zeros(3),side)
            vals=[];T=0.
            while T<l and len(vals)<7:
                x,_,_,L=tree.ray_cast(tuple(q+T*dv),tuple(dv),l-T)
                if x is None:break
                vals.append(float(T+L));T+=L+.023
            return np.asarray(vals)
        for x in (-21.19,-.372,21.51):
            for y in (-19.64,-3.761,17.84):
                for z in (259.513,263.41,270.38):
                    q=hits((x,y,z),(0.,0.,-1.),103.)
                    assert len(q)==0,(side,x,y,z,q,"open sock cuff")
        for z in (146.329,167.481,198.53,230.237):
            for a in (np.arange(24)+.314)*TAU/24:
                h=hits((3.61,-5.09,z),(math.cos(a),math.sin(a),0.),81.)
                assert len(h)==2 and 26.<h[0]<46.8 and 1.31<h[1]-h[0]<2.46,(o.name,z,a,h)
                radii.append(h[0]);thickwall.append(h[1]-h[0])
        rr=[]
        for a in (np.arange(217)+.412)*TAU/217:
            h=hits((3.61,-5.09,226.37),(math.cos(a),math.sin(a),0.),81.)
            assert len(h)==2
            rr.append(h[1])
        R=np.asarray(rr)
        residue=R-sum(np.roll(R,j) for j in range(-4,5))/9.
        contrast=np.percentile(residue,92)-np.percentile(residue,8)
        peaks=int(np.sum((residue>np.roll(residue,1))&(residue>np.roll(residue,-1))&(residue>.30)))
        assert 26<=peaks<=34 and contrast>1.25,(side,peaks,contrast)
        rib.append((peaks,float(contrast)))
        for z in (22.54,24.17,26.19):
            for x in (2.683,5.221,7.451):
                d=hits((x,-200.31,z),(0.,-1.,0.),59.)
                assert len(d)==2 and 33.4<d[0]<42.7 and .7<d[1]-d[0]<3.9,(side,z,x,d,"connected round toe")
                toes.append(float(d[0]))
        for z in (31.25,34.87,38.17):
            for x in (-4.31,1.762,6.463):
                d=hits((x,30.19,z),(0.,1.,0.),51.)
                assert len(d)==2 and 23.5<d[0]<31.2 and .70<d[1]-d[0]<3.41,(side,z,x,d,"heel pocket closed behind")
                heels.append(float(d[0]))
        for x in (-8.71,2.719,12.88):
            h=hits((x,-11.23,270.18),(0.,0.,-1.),302.)
            assert len(h)==2 and 260.<h[0]<269.9 and 1.75<h[1]-h[0]<2.94,(side,x,h,"continuous throat to knit sole")
            sole.append(float(h[1]-h[0]))
        for x in (-19.53,.219,20.41):
            d=hits((x,-176.71,62.14),(0.,0.,-1.),86.)
            assert len(d)==4 and 34.2<d[2]-d[1]<47. and 1.4<d[3]-d[2]<2.85,(side,x,d,"toe box interior")
    assert len(world)==2
    lo=sorted(world,key=lambda a:float(a[:,0].mean()))
    gap=lo[1][:,0].min()-lo[0][:,0].max()
    D=np.ptp(np.concatenate(world),axis=0)
    assert 42.0<gap<45.5 and 270.3<D[0]<275.6 and 333.5<D[1]<337.9 and 251.<D[2]<256.2,(gap,D)
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,hollow_sock_meshes=2,category_count=1,
           arranged_pair_dims_mm=D.tolist(),left_right_clear_separation_mm=float(gap),open_cuff_path_checks=54,
           fitted_cuff_inner_radius_mm=[min(radii),max(radii)],actual_cuff_wall_mm=[min(thickwall),max(thickwall)],
           geometric_cuff_ribs_and_relief_mm=rib,measured_closed_toe_mm=[min(toes),max(toes)],
           measured_heel_pocket_mm=[min(heels),max(heels)],measured_sole_thickness_mm=[min(sole),max(sole)],
           note="One matched adult-size pair. No wearer, props, stitched logos or additional categories.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H233 AUDIT PASS",raw,flush=True)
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
    for o in parts:o.location.z+=.00042-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark smoked plum dressing surface")
    stage.diffuse_color=(.026,.016,.019,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed merino",(-.478,-.468,.431),13.5,.195,.426,(1.,.934,.866)),
        ("Fine rear rim",(.394,.317,.428),10.3,.164,.363,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.326,-.294,.275),4.2,.215,.303,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.068,.123))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed merino studio record")
    o=bpy.data.objects.new("Washed merino studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="heel":
        o.location=(.362,.466,.269);aim(o,(.034,-.002,.073));d.ortho_scale=.309
    elif view=="hero":
        o.location=(.469,-.666,.429);aim(o,(0.,-.080,.128));framed(o,parts,size)
    elif view=="back":
        o.location=(-.526,.611,.400);aim(o,(0.,-.065,.127));framed(o,parts,size)
    else:
        o.location=(.318,-.213,.408);aim(o,(.042,-.030,.193));d.ortho_scale=.257
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.59
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H233 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","heel"),nargs="?")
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
