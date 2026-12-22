"""H232 Mulberry: original inverted-box-pleat A-line midi skirt.
Design precedents only; no vendor patterns, model, texture or marks:
https://www.seasaltcornwall.com/rosewall-organic-cotton-twill-midi-skirt
https://www.eileenfisher.com/puckered-organic-linen-pocket-skirt/197223522690.html
Continuous linen-blend shell with actual returning cloth folds, two blind
in-seam pockets, a faced waist, and a genuinely open back walking vent.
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

ASSET="H232";STEM="h232-mulberry-box-pleat-midi-skirt";M=.001
TAU=math.tau;U0=2.966;VENT=182.
PLEAT=((-.587,.264,16.2),(.644,.256,16.9))
CUT=((4.556,4.702,532.,647.),(7.777,7.928,532.,647.))
ZP=np.array((0.,45.,114.,220.,316.,417.,503.,578.,633.,675.,707.,719.))
RX=(293.,284.,268.,248.,232.,215.,199.,192.,175.,155.,149.,148.5)
RY=(215.,210.,201.,187.,175.,164.,152.,146.,137.,122.,119.,118.3)
XP=np.array((0.,.146,.291,.429,.577,.724,.858,1.))
FP=np.array((0.,.346,.634,.302,.563,.758,.901,1.))
DP=np.array((-1.,-.91,-.57,.67,.95,.62,.19,0.))
ZIP=5.021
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

def fbase(u,z,w=0.,pleat=True):
    u,z=np.broadcast_arrays(u,z);a=u
    floor=1.-S((z-28.)/691.)
    q=(u-U0)/TAU;gap=.115*(1.-S(z/VENT))*(np.exp(-q/.053)-np.exp(-(1.-q)/.053))
    a=a+gap
    natural=(2.3+6.1*floor)*(0.70*np.sin(5*a+.014*z)+.24*np.sin(11*a-.025*z+.5))
    natural+=floor*(4.2*np.sin(3.*a+.006*z)+1.18*np.sin(19*a+.033*z+.46))
    hz=(4.7*np.sin(4*a+.4)+4.25*np.cos(6*a-.43)+1.83*np.cos(9*a))*floor**3
    hz+=S((z-668.)/51.)*(3.0*np.sin(a+.45)+3.5*np.cos(2.*a-.7))
    if pleat:
        dx=np.zeros_like(a);off=np.zeros_like(a)
        for i,(c,b,d) in enumerate(PLEAT):
            C=c+floor*(.046*np.sin(.010*z+i*1.1)+.031*np.cos(.014*z+i))
            v=np.arctan2(np.sin(a-C),np.cos(a-C));p=np.clip(abs(v)/b,0.,1.)
            # Rounded physical turn-backs, with separate parallel fronts and
            # bottom fold layers. Retreating tangent values are intentional.
            wt=(1.-S((z-586.)/99.))*(.64+.36*S((z-51.)/164.))
            turn=b*np.sign(v)*(cubic(p,XP,FP)-p)*wt
            dx+=turn
            # Release and grow down the skirt without a sinusoidal score line.
            depth=d*(.75+.24*floor+.09*np.sin(.009*z+i*.71))
            off+=depth*cubic(p,XP,DP)*(1.-S((z-628.)/66.))
        a=a+dx
        natural+=off
        for C,B in ((-2.201,5.0),(2.217,5.5)):
            v=np.arctan2(np.sin(a-C),np.cos(a-C))
            natural+=B*np.exp(-(v/.187)**2)*(1.-S((z-490.)/212.))*S(z/107.)
    X=(cubic(z,ZP,RX)+natural+w)*np.sin(a)+(3.+5.7*floor)*np.sin(.0071*z+.51)
    Y=-(cubic(z,ZP,RY)+.79*natural+w)*np.cos(a)+2.+6.7*floor*np.cos(.0091*z+.98)
    return stack(X,Y,z+hz)

def normal(u,z):
    R=fbase(u+.00023,z)-fbase(u-.00023,z)
    V=fbase(u,z+.048)-fbase(u,z-.048)
    return unit(np.cross(R,V))

def panel():
    U=np.unique(np.r_[np.linspace(U0,U0+TAU,342),np.asarray(CUT)[:,:2].ravel(),[ZIP]])
    Z=np.unique(np.r_[np.linspace(719.,0.,127),ZP,[VENT],np.asarray(CUT)[:,2:].ravel()])[::-1]
    u,z=np.meshgrid(U,Z);p=fbase(u,z)
    ny,nx=u.shape
    V=p.reshape(-1,3).tolist();I=np.arange(nx*ny).reshape((ny,nx));F=[]
    # The centre-back fabric seam exists above VENT; below it, each leaf
    # remains a separate finished edge with real clearance between them.
    I[Z>=VENT,-1]=I[Z>=VENT,0]
    w=np.full(u.shape,.82)
    pockets=[]
    for l,r,b,t in CUT:
        i=int(np.argmin(abs(U-l)));k=int(np.argmin(abs(U-r)))
        a=int(np.argmin(abs(Z-t)));c=int(np.argmin(abs(Z-b)))
        pockets.append((i,k,a,c))
        a0=np.maximum(np.maximum(l-u,u-r),0.)
        b0=np.maximum(np.maximum(b-z,z-t),0.)
        w-=.54*np.exp(-(a0/.034)**2-(b0/6.8)**2)
    W=w.ravel().tolist()
    for j in range(ny-1):
        for i in range(nx-1):
            if any(l<=i<r and a<=j<b for l,r,a,b in pockets):continue
            F.append((I[j,i],I[j+1,i],I[j+1,i+1],I[j,i+1]))
    rings=[]
    for idx,(l,r,a,b) in enumerate(pockets):
        k=([I[a,i] for i in range(r,l-1,-1)]+[I[j,l] for j in range(a+1,b+1)]+
           [I[b,i] for i in range(l+1,r+1)]+[I[j,r] for j in range(b-1,a,-1)])
        A=np.asarray([V[i] for i in k])
        Uc=.5*(U[l]+U[r]);Zc=.5*(Z[a]+Z[b])
        P0=np.asarray([(u.flat[i],z.flat[i]) for i in k]);du=P0[:,0]-Uc;dz=P0[:,1]-Zc
        sg=1. if idx==0 else -1.
        N=normal(Uc,Zc)
        for t in (.022,.046,.074,.122,.184,.278,.415,.572,.734,.880,1.):
            tu=1.-.16*(1.-np.exp(-t/.070))+2.40*S((t-.100)/.71)
            tz=1.-.058*(1.-np.exp(-t/.072))-.197*S(t)
            U1=Uc+du*tu+sg*.005*S(t);Z1=Zc+dz*tz-24.*S(t)
            P=fbase(U1,Z1,-48.1*t)
            n=len(V);q=len(P);V.extend(P.tolist());W.extend([.28+.49*S(t/.54)]*q)
            F.extend((k[i],k[(i+1)%q],n+(i+1)%q,n+i)for i in range(q))
            k=list(range(n,n+q))
        c=len(V);V.append(fbase(Uc+sg*.005,Zc-24.,-48.1).tolist());W.append(.77)
        F.extend((k[i],k[(i+1)%len(k)],c) for i in range(len(k)))
        rings.append((A,N))
    return thick(V,F,W),rings

def waistband():
    A=np.linspace(U0,U0+TAU,196,endpoint=False)
    Z=np.array((718.8,718.0,716.8,715.1,712.,705.,697.,689.,681.,675.,671.,668.7))
    W=np.array((1.36,2.49,3.17,3.66,3.83,3.80,3.67,3.61,3.54,3.39,2.49,1.17))
    P=fbase(A[None,:],Z[:,None],W[:,None])
    n=len(A);f=[]
    for i in range(len(Z)-1):f.extend(rows(i*n,(i+1)*n,n))
    return thick(P.reshape(-1,3),f,3.91)

def tube_pull(C,E,N,D):
    # A real rounded open rectangular zipper eye, not a painted dark inset.
    a=(np.arange(64)+.38)*TAU/64
    x=3.03*np.sign(np.cos(a))*np.sqrt(abs(np.cos(a)))
    z=6.97*np.sign(np.sin(a))*np.sqrt(abs(np.sin(a)))
    P=C+x[:,None]*E+z[:,None]*D+(.71+.47*np.sin(a))[:,None]*N
    return cord(P,1.17,True,N=12)

def zip_parts():
    q=fbase(ZIP,684.,2.2);N=normal(ZIP,684.);E=unit(np.cross((0.,0.,1.),N))
    D=unit(np.cross(N,E));P=q+2.1*N-2.3*D
    c0=fbase(ZIP,691.5,1.55);c1=fbase(ZIP,686.2,2.45)
    stop=cord(np.stack((c0-.66*E,c0+c0*0.,c1+.34*E)),1.77,N=12)
    return concat((tube_pull(P,E,N,D),stop)),(P,E,N,D)

def design():
    s,r=panel();zipper,_=zip_parts()
    T=np.linspace(U0,U0+TAU,378)
    trace=[cord(fbase(T,np.full_like(T,7.25),.65),.99)]
    for U in (U0+.0018,U0+TAU-.0018):
        z=np.linspace(4.3,176.1,69)
        trace.append(cord(fbase(np.full_like(z,U),z,.76),1.15))
    z=np.full(19,186.8);u=np.linspace(U0-.0145,U0+.0145,len(z))%TAU
    u=np.where(u<U0,u+TAU,u)
    # Do not carry the wrapping of the angle through the fan of the seam;
    # above the vent the aperture correction is exactly zero.
    trace.append(cord(fbase(u,z,.72),1.19))
    for z in (675.5,715.6):
        U=np.linspace(U0,U0+TAU,285,endpoint=False)
        trace.append(cord(fbase(U,np.full_like(U,z),3.80),.70,True))
    for a0 in (4.082,8.481):
        z=np.linspace(607.5,669.6,33);a=a0+.047*S((z-607.5)/62.1)
        trace.append(cord(fbase(a,z,.38),.63))
    edge=[]
    for a,N in r:edge.append(cord(a+.24*N,1.10,True))
    z=np.linspace(592.,693.4,53)
    a=ZIP+.015+.005*S((z-592.)/76.)
    edge.append(cord(fbase(a,z,.71),.96))
    return [("01 / Continuous linen shell, true inverted box pleats and blind side-pockets","body",s),
            ("02 / Faced doubled waistband with softened rolled edge","band",waistband()),
            ("03 / Deep hem, stitched vent leaves and waistband rows","thread",concat(trace)),
            ("04 / Roll-bound pocket mouths and discreet fixed zip seam","thread",concat(edge)),
            ("05 / Closed-side fastening with true open pull eye","bronze",zipper)]

MATS={
 "body":("01 Warm mulberry garment-washed linen blend",(.218,.086,.111),.89,.22),
 "band":("02 Muted damson linen facing",(.166,.067,.091),.85,.18),
 "thread":("03 Complementary dark prune seam thread",(.153,.054,.074),.84,.08),
 "bronze":("04 Soft dark satin brass zipper pull",(.305,.135,.063),.34,.00),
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
    if kind not in ("body","band"):return a
    u,v=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(232)
    warp=np.sin(TAU*(82*u+.17*np.cos(TAU*9*v)+.06*np.sin(TAU*14*u)))
    weft=np.sin(TAU*(76*v+.13*np.cos(TAU*7*u)+.071*np.sin(TAU*10*v)))
    slub=.026*np.sin(TAU*(154*u-33*v))+.019*np.cos(TAU*(19*u+7*v))
    ff=.044*weft+.051*warp+.066*warp*weft+.018*rng.standard_normal(u.shape)+slub
    ff+=.013*np.cos(TAU*(7*u+4*v))+.010*np.sin(TAU*(13*u-3*v))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    t=z.new("ShaderNodeTexImage");t.image=img(n+" / original irregular washed linen slub albedo",color)
    l.new(t.outputs["Color"],p.inputs["Base Color"])
    uv=z.new("ShaderNodeTexCoord");f=z.new("ShaderNodeTexNoise");b=z.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=2210.;f.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.22;b.inputs["Distance"].default_value=.00013
    l.new(uv.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"])
    return a

def obj(n,g,m):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    q=a.uv_layers.new(name="Portable linen UV aligned to garment grain")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Ghost-draped A-line midi skirt; inverted box folds, hem vent, actual sewn-in side pockets. Concealed side closure in modeled closed pose."
    mats={k:mat(*p,k) for k,p in MATS.items()}
    for n,k,g in design():obj(n,g,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H232 BUILD COMPLETE",out,flush=True)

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
    assert len(parts)==len(s.objects)==5
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.materials and o.data.uv_layers
        t=topology(v,f);V=vol(v,f)
        assert t==0 and V>0.,(o.name,t,V)
        if o.name.startswith("01"):assert 8.05e5<V<9.18e5,V
        Q[o.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==5
    def ray(k,p,d,m):
        H,_,_,D=Q[k][1].ray_cast(tuple(p),tuple(d),m)
        if H is None:return None
        return float(D)
    def crossings(k,p,d,m):
        changes=[];T=0.;p=np.array(p)
        while T<m and len(changes)<12:
            h=ray(k,p+T*d,d,m-T)
            if h is None:break
            changes.append(h+T);T+=h+.021
        return np.asarray(changes)
    for x in (-87.42,2.168,74.319):
        for y in (-51.243,3.561,56.783):
            for k in ("01","02"):
                assert ray(k,(x,y,751.71),(0.,0.,-1.),63.) is None
            assert ray("01",(x,y,-24.81),(0.,0.,1.),198.) is None
    # Six interfaces certify three differently spaced actual layers; a
    # painted stripe or a simple embossed wave gives only two intersections.
    pleatR=[]
    for i,(c,w,depth) in enumerate(PLEAT):
        u0=(c-U0)%TAU+U0
        for z in (125.197,253.866,415.248):
            floor=1.-S((z-28.)/691.)
            C=u0+floor*(.046*np.sin(.010*z+i*1.1)+.031*np.cos(.014*z+i))
            N=unit(np.cross(fbase(C+.0003,z,pleat=False)-fbase(C-.0003,z,pleat=False),(0.,0.,1.)))
            for side in (-1,1):
                for a in (.4103,.4793):
                    U=C+a*w*side;P=fbase(U,z,pleat=False)
                    hit=crossings("01",P+55.*N,-N,112.)
                    assert len(hit)==6,(i,z,side,a,hit)
                    gap=np.diff(hit)[[1,3]]
                    assert min(gap)>1.58 and max(gap)<25. and 14.<hit[-1]-hit[0]<34.,(i,z,side,gap)
                    pleatR.extend(gap.tolist())
    pockets=[];mouth=[]
    for i,(l,r,b,t) in enumerate(CUT):
        H=[]
        for u in (.251,.50,.749):
            for z in (.227,.412,.606):
                U=l+(r-l)*u;Z=b+(t-b)*z;P=fbase(U,Z);N=normal(U,Z)
                h=ray("01",P+24.*N,-N,123.)
                assert h and 31.<h-24.<53.,(i,u,z,h)
                H.append(h-24.)
        for U in (l-.044,r+.044):
            Z=b+.417*(t-b);P=fbase(U,Z);N=normal(U,Z)
            h=ray("01",P+12.*N,-N,21.)
            assert h and 11.13<h<12.87,(i,U,h)
        pockets.append([min(H),max(H)])
        z0=b+.417*(t-b)
        span=float(np.linalg.norm(fbase(l,z0)-fbase(r,z0)))
        assert 19.9<span<25.,(i,span)
        mouth.append(span)
    vent_mid=[]
    N=unit(np.array((math.sin(U0),-math.cos(U0),0.)));E=unit(np.cross((0.,0.,1.),N))
    for z,w1,w2 in ((27.34,20.,41.),(63.84,14.,33.),(104.26,7.4,17.9),(132.13,3.3,9.6)):
        P=.5*(fbase(U0,z)+fbase(U0+TAU,z))
        H=ray("01",P+40.*N,-N,86.)
        assert H is None,(z,H,"aperture centre")
        for sign in (-1,1):
            assert ray("01",P+40.*N+E*sign*w1,-N,86.) is None,(z,sign,"walking clearance")
            R=ray("01",P+40.*N+E*sign*w2,-N,86.)
            assert R and 29.<R<53.,(z,sign,R,"genuine fabric beside vent")
        vent_mid.append([z,2*w1,2*w2])
    for z in (190.19,216.26,272.15):
        P=fbase(U0,z);d=ray("01",P+40.*N,-N,86.)
        assert d and 38.7<d<41.3,(z,d,"sewn seam above the open vent")
    P,E,N,D=zip_parts()[1]
    for x in (-.82,.368,.916):
        assert ray("05",P+.843*D+x*E+20.*N,-N,38.) is None,(x,"pull eye")
    assert ray("05",P+.843*D+2.857*E+20.*N,-N,38.)
    dim=np.ptp(np.concatenate([o[0] for o in Q.values()]),axis=0)
    assert 576.<dim[0]<598. and 425.<dim[1]<455. and 725.<dim[2]<745.,dim
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=len(parts),
           draped_dims_mm=dim.tolist(),genuine_inverted_folds=len(PLEAT),
           fold_layer_gap_checks=len(pleatR),fold_air_gap_mm=[min(pleatR),max(pleatR)],
           open_waist_and_hem_gauge_checks=27,side_pocket_depth_mm=pockets,side_pocket_mouth_mm=mouth,
           open_back_vent_width_brackets_mm=vent_mid,true_zipeye_through_checks=3,
           note="One A-line box-pleat skirt, naturally draped, no human mesh. Concealed side zip is in closed pose.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H232 AUDIT PASS",raw,flush=True)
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
    stage=mat("Studio only / smoked umber dressing area",(.021,.027,.022),.955,0.,"stage")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed linen",(-.685,-.784,.807),47,.300,.818,(1.,.934,.866)),
        ("Fine rear rim",(.536,.481,.855),35,.221,.775,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.402,-.582,.461),9.6,.374,.554,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.01,.399))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed linen studio record")
    o=bpy.data.objects.new("Washed linen studio record",d);s.collection.objects.link(o);s.camera=o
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
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.73
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H232 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","vent"),nargs="?")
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
