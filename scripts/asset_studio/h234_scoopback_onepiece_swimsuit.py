"""H234 Brine: original modest-coverage pool one-piece, no figure or hanger.
Functional references only; no vendor patterns, geometry, surface art or logos:
https://www.landsend.com/products/womens-chlorine-resistant-soft-cup-tugless-sporty-one-piece-swimsuit/id_406782
https://speedo.com/en-us/collections/women-sale/products/womens-jetstream-textured-bound-scoop-swimsuit-navy-white-8a000108002
One continuous garment shell including the two shoulder bridges and lined
crotch, with genuine neckline, armholes and two leg openings, in an editorial ghost pose.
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

ASSET="H234";STEM="h234-brine-scoopback-onepiece-swimsuit";M=.001
TAU=math.tau;N=384;MID=N//2;K1=29;K2=47;KB1=29;KB2=47;GAP=16
TOPT=np.array((0.,.23,.46,.60,.75,.90,1.06,1.27,1.51,1.73,1.94,2.13,2.33,2.50,2.66,2.83,3.01,math.pi))
TOPZ=(526.,529.5,544.,551.7,546.,528.5,503.,473.,455.,451.,455.5,469.,491.5,496.,483.,453.,423.,409.)
Z=np.array((0.,15.,32.,64.,94.,121.,150.,178.,207.,241.,279.,321.,370.,421.,464.,501.,551.,580.))
RX=(115.,117.,130.,142.,156.,169.,174.,177.,173.,165.,157.,149.,154.,160.,162.,155.,145.,143.)
RY=(52.,58.,66.,77.,94.,111.,118.,120.,115.,104.,96.,91.,91.,96.,103.,98.,87.,80.)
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

def limits(u):
    a=abs(u)
    z0=9.7+150.4*abs(np.sin(u))**1.72
    z0+=9.2*np.cos(u)*abs(np.sin(u))**1.8
    z0-=.93*np.sin(3.*u)
    z1=cubic(a,TOPT,TOPZ)+1.58*np.sin(3.0*u)+.55*np.sin(7.*u)
    return z0,z1

def outline(u,t,offset=0.):
    u,t=np.broadcast_arrays(u,t)
    L,H=limits(u);z=(1.-t)*L+t*H
    torso=(1.-S((z-60.)/160.))*(.75*np.sin(7.*u-.021*z)+.63*np.cos(9.*u+.012*z))
    torso+=1.21*np.sin(5.*u+z*.012)+1.28*np.cos(8.*u-z*.019)
    # Soft shallow fabric puckering, not human sculpted features.
    torso+=2.38*np.exp(-((z-290.)/48.)**2)*np.sin(4.*u+.038*z)
    torso+=1.82*np.exp(-((z-383.)/56.)**2)*np.sin(6.*u-.027*z+.5)
    z0=(.41*np.sin(3.*u+.36)+.38*np.cos(7.*u))*np.sin(math.pi*t)**2
    x=(cubic(z,Z,RX)+torso+offset)*np.sin(u)+2.71*np.sin(.008*z+.44)
    y=-(cubic(z,Z,RY)+.84*torso+offset)*np.cos(u)
    y+=.017*(z-240.)+4.25*np.sin(z*.0077-.6)
    y+=2.17*np.sin(u)**2
    return stack(x,y,z+z0)

def loops(F):
    e={}
    for p in F:
        for i,j in zip(p,p[1:]+p[:1]):
            k=tuple(sorted((i,j)))
            if k in e:
                assert e[k]==(j,i),(i,j,"sewn pattern winding")
                del e[k]
            else:e[k]=(i,j)
    nexts={i:j for i,j in e.values()}
    assert len(nexts)==len(e)==len(set(nexts.values())),len(e)
    ds={}
    while nexts:
        a=min(nexts);trail=[a];q=nexts.pop(a)
        while q!=a:
            trail.append(q);q=nexts.pop(q)
        ds[a]=np.asarray(trail)
    return list(ds.values())

def strap(A,B,side,t):
    """Smooth broad shoulder bridge sharing actual panel boundary vertices."""
    p=A+np.array((-side*4.9,-9.5,175.7))
    q=B+np.array((-side*6.6,7.0,223.9))
    sep=np.linspace(-1.,1.,len(A))
    width=1.10*np.sin(math.pi*t)*sep**2
    P=((1.-t)**3)*A+3.*t*(1.-t)**2*p+3.*t*t*(1.-t)*q+t**3*B
    P[:,2]+=.99*width
    P[:,0]+=(1.-np.cos(math.pi*t*2.))*.71*sep
    P[:,1]+=.58*np.sin(TAU*t)*sep
    return P

def gusset(A,B,t):
    # Slightly round, laterally formed laminated crotch, not a flat cap.
    xi=np.linspace(-1.,1.,len(A))
    p=A+np.array((0.,12.4,-12.6))
    q=B+np.array((0.,-13.2,-12.9))
    P=((1.-t)**3)*A+3.*t*(1.-t)**2*p+3.*t*t*(1.-t)*q+t**3*B
    P[:,0]=2.47+(P[:,0]-2.47)*(1.-.145*np.sin(math.pi*t))
    P[:,2]-=2.30*np.sin(math.pi*t)
    P[:,2]+=.62*xi*xi*np.sin(math.pi*t)
    return P

def pattern():
    U=np.arange(N)*TAU/N-math.pi
    t=np.linspace(1.,0.,138)
    a,b=np.meshgrid(U,t)
    A=outline(a,b)
    V=A.reshape(-1,3).tolist()
    F=[q for j in range(len(t)-1) for q in rows(j*N,(j+1)*N,N)]
    Outer={}
    for side in (-1,1):
        i=(list(range(MID-K2,MID-K1+1)) if side<0 else list(range(MID+K1,MID+K2+1)))
        g=[(N-(p-MID))%N for p in i]
        q=len(i)
        Ax=np.asarray([V[j] for j in i]);Bx=np.asarray([V[j] for j in g])
        path=[Ax]
        for T in np.linspace(0.,1.,69)[1:-1]:
            P=strap(Ax,Bx,side,T)
            d0=len(V);V.extend(P.tolist());k=list(range(d0,d0+q))
            F.extend((i[j],i[j+1],k[j+1],k[j]) for j in range(q-1))
            i=k;path.append(P)
        F.extend((i[j],i[j+1],g[j+1],g[j]) for j in range(q-1))
        Outer[side]=np.asarray(path+[Bx])
    start=(len(t)-1)*N
    i=[start+MID+j for j in range(GAP,-GAP-1,-1)]
    g=[start+(N-(p-start-MID))%N for p in i]
    q=len(i);front=np.asarray([V[j] for j in i]);back=np.asarray([V[j] for j in g])
    for t1 in np.linspace(0.,1.,54)[1:-1]:
        P=gusset(front,back,t1)
        d0=len(V);V.extend(P.tolist());k=list(range(d0,d0+q))
        F.extend((i[j],i[j+1],k[j+1],k[j]) for j in range(q-1));i=k
    F.extend((i[j],i[j+1],g[j+1],g[j]) for j in range(q-1))
    G=loops(F)
    assert len(G)==5 and min(map(len,G))>113
    V=np.asarray(V)
    w=1.44+.66*(1.-S((V[:,2]-14.)/62.))*S((50.-abs(V[:,0]))/20.)+.30*S((V[:,2]-475.)/182.)
    D=thick(V,F,w)
    return D,G,Outer,len(F)

def binding(path,inside):
    P=.52*path+.48*inside
    n=unit(path-inside)
    T=unit(np.roll(P,-1,axis=0)-np.roll(P,1,axis=0))
    n=unit(n-np.sum(n*T,axis=1)[:,None]*T)
    W=unit(np.cross(T,n));n=unit(np.cross(W,T))
    P+=.24*n
    a=(np.arange(12)+.211)*TAU/12
    X=P[:,None,:]+n[:,None,:]*(1.43*np.cos(a))[None,:,None]+W[:,None,:]*(1.85*np.sin(a))[None,:,None]
    q=len(a);m=len(P)
    F=[p for i in range(m) for p in rows(i*q,((i+1)%m)*q,q)]
    return data(X.reshape((-1,3)),F)

def components():
    D,G,arms,j=pattern();v,f=D;n=len(v)//2
    all=[binding(v[g],v[g+n]) for g in G]
    # Subdued double-needle princess side seams follow the actual cut.
    seams=[]
    for side in (-1,1):
        s=np.linspace(.062,.953,146)
        phi=side*(1.139+.163*S((s-.18)/.7))
        for du,w in ((-.014,.55),(.014,.55)):
            p=outline(phi+side*du,s,.52)
            seams.append(cord(p,w,N=8))
    return D,concat(all),concat(seams),j

def main_material(v,F,k):
    n=len(v)//2
    A=np.zeros(len(F),dtype=np.int32)
    assert k>=137*N
    u=np.abs((np.arange(N)+.5)*TAU/N-math.pi)
    t=1.-(np.arange(137)+.5)/137.
    side=(u[None,:]>(1.139+.163*S((t-.18)/.7))[:,None])&(u[None,:]<2.15)
    A[:137*N]=side.ravel().astype(np.int32)
    mid=np.mean(v[np.asarray(F)],axis=1)
    x,y,z=mid.T
    A[k:2*k]=2
    A[2*k:]=2
    A[(np.arange(len(F))>=k)&(np.arange(len(F))<2*k)&(z<48.)&(abs(x)<48.)]=3
    return A

MATS=(
("01 Dark eucalyptus matte swim jersey",(.067,.189,.172),.79,.13),
("02 Deep blue-green side inset",(.052,.127,.127),.80,.11),
("03 Quiet charcoal-teal full lining",(.055,.093,.098),.88,.15),
("04 Doubling panel in wicking moss mock jersey",(.074,.123,.112),.88,.17),
("05 Warm saddle-color elastic binding",(.442,.222,.100),.80,.12),
("06 Muted golden-tan double needle thread",(.308,.156,.081),.85,.09),
)
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def jersey(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    ru=(U*(70 if k!=4 else 57)+.072*np.sin(TAU*9*V))%1.
    rv=(V*71+.044*np.cos(TAU*13*U))%1.
    x=(2.*ru-1.);yz=.18+.69*(abs(x)**1.27)
    tip=abs(((rv-yz+.5)%1.)-.5)
    y1=np.exp(-(tip/.068)**2);y2=np.exp(-((tip-.073)/.092)**2)
    wrap=.085*y1-.035*y2+.033*np.sin(TAU*ru)*y1
    rng=np.random.default_rng(234+k)
    grain=rng.normal(0.,.018,size=U.shape)
    fleck=((np.cos(TAU*(12*V+17*U))+.81*np.cos(TAU*(21*U-4*V))+.53*np.sin(TAU*(31*U+12*V))))
    ff=wrap+grain+.039*fleck+.017*np.cos(TAU*(112*U+171*V))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    img0=d.new("ShaderNodeTexImage");img0.image=img(n+" / original matte swim knit and binding albedo",color)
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
    u=a.uv_layers.new(name="Circumferential swim-jersey grain")
    az=(np.arctan2(v[:,0]-1.1,-v[:,1])+math.pi)/TAU
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    uv=stack(az[ids].copy(),v[ids,2]/144.)
    for p in a.polygons:
        I=slice(p.loop_start,p.loop_start+p.loop_total)
        if np.ptp(uv[I,0])>.5:uv[I,0]+=uv[I,0]<.5
    uv[:,0]*=6.14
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Modest-coverage scoopback pool suit in editorial drape, no model or hanger; separate apertures and inner lining."
    mats=[jersey(*p,k) for k,p in enumerate(MATS)]
    body,bind,seams,k=components()
    base=obj("01 / Lined pool jersey and integral shoulder bridges",body,mats[:4],main_material(*body,k))
    base["lumen"]="Five true garment openings; soft lined bridge and five continuous folded binding loops."
    obj("02 / Saddle elastic binding on the five apertures",bind,[mats[4]])
    obj("03 / Two toned double-needle side seam rows",seams,[mats[5]])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H234 BUILD COMPLETE",out,flush=True)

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
    assert len(parts)==len(s.objects)==3
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.materials and o.data.uv_layers
        k=o.name[:2];e=topology(v,f);V=vol(v,f)
        assert e==0 and V>0.,(o.name,e,V)
        assert len(o.data.materials)==(4 if k=="01" else 1),(k,len(o.data.materials))
        if k in ("01","02"):
            c=component_count(v,f)
            assert c==(1 if k=="01" else 5),(k,c)
        if k=="01":assert 550000.<V<579000.,V
        Q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==3
    def measures(k,p,d,m=800.):
        vals=[];T=0.;p=np.asarray(p);d=np.asarray(d)
        while T<m and len(vals)<8:
            H,_,_,R=Q[k][1].ray_cast(tuple(p+T*d),tuple(d),m-T)
            if H is None:break
            vals.append(T+R);T+=R+.021
        return np.asarray(vals)
    for x in (-33.13,-.618,31.617):
        for y in (-27.8,4.73,35.91):
            P=(x,y,721.89)
            assert not len(measures("01",P,(0.,0.,-1.),344.)),(x,y,"open neckline")
            assert not len(measures("02",P,(0.,0.,-1.),344.)),(x,y,"unblocked neckline")
    for sgn in (-1,1):
        for z in (487.13,512.37,546.46):
            for y in (-21.15,.193,24.48,47.14):
                p=(sgn*241.381,y,z);d=(-sgn,0.,0.)
                assert not len(measures("01",p,d,169.)),(sgn,z,y,"open armhole")
                assert not len(measures("02",p,d,169.)),(sgn,z,y,"binding preserves armhole")
        for x in (65.23,93.632,118.117,133.392):
            for y in (-38.916,-9.781,25.314,39.767):
                P=(sgn*x,y,-21.63)
                assert not len(measures("01",P,(0.,0.,1.),200.)),(sgn,x,y,"open leg")
                assert not len(measures("02",P,(0.,0.,1.),195.)),(sgn,x,y,"binding preserves leg")
        for z in (355.89,406.36):
            D=measures("01",(sgn*246.71,2.19,z),(-sgn,0.,0.),151.)
            assert len(D)==2 and 70.<D[0]<113. and 1.17<D[1]-D[0]<2.19,(sgn,z,D,"side coverage before armhole")
    strap=[]
    for x in (-94.117,-84.274,-74.322,71.874,82.631,93.623):
        for y in (-17.27,4.92,20.71):
            H=measures("01",(x,y,721.19),(0.,0.,-1.),90.)
            assert len(H)==2 and 42.5<H[0]<67. and 1.60<H[1]-H[0]<2.49,(x,y,H,"load-bearing continuous strap")
            strap.append(float(H[1]-H[0]))
    for x in (-117.31,-50.863,48.91,111.77):
        assert not len(measures("01",(x,5.271,721.81),(0.,0.,-1.),95.)),(x,"separate shoulder margins")
    gusset=[]
    for x in (-13.187,2.487,17.863):
        for y in (-38.173,1.493,32.891):
            H=measures("01",(x,y,-21.18),(0.,0.,1.),69.)
            assert len(H)==2 and 18.4<H[0]<32.6 and 1.98<H[1]-H[0]<2.69,(x,y,H,"real reinforced lower join")
            gusset.append(float(H[1]-H[0]))
    a=Q["01"][0]
    f=a[(abs(a[:,0]-1.7)<3.5)&(a[:,1]<-64.)&(a[:,2]>380.)]
    b=a[(abs(a[:,0]-1.7)<3.5)&(a[:,1]>68.)&(a[:,2]>380.)]
    D=float(f[:,2].max()-b[:,2].max())
    assert 104.<D<132.,D
    dim=np.ptp(np.concatenate([o[0] for o in Q.values()]),axis=0)
    assert 345.<dim[0]<360. and 233.<dim[1]<246. and 672.<dim[2]<686.,dim
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,garment_shells=1,editable_parts=3,
           binding_aperture_loops=5,draped_dims_mm=dim.tolist(),open_neckline_through_gauges=9,
           unobstructed_armhole_through_gauges=24,unobstructed_leg_through_gauges=32,
           integral_strap_checks=len(strap),strap_wall_mm=[min(strap),max(strap)],
           physical_reinforced_liner_mm=[min(gusset),max(gusset)],measured_rear_scoop_below_front_mm=D,
           note="One modest-coverage pool one-piece. Two shoulder bridges are part of the same continuous shell, no mannequin or skin geometry.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H234 AUDIT PASS",raw,flush=True)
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
    for o in parts:o.location.z+=.027-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark ink and aged cedar studio stage")
    stage.diffuse_color=(.028,.021,.016,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed swim knit",(-.672,-.831,.861),49.5,.310,.665,(1.,.934,.866)),
        ("Fine rear rim",(.565,.469,.810),30.3,.197,.603,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.496,-.518,.375),9.0,.328,.404,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.010,.389))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed swim knit studio record")
    o=bpy.data.objects.new("Washed swim knit studio record",d);s.collection.objects.link(o);s.camera=o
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
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.48
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H234 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","lining"),nargs="?")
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
