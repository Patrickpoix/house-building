"""H245 Cedar Point: matched, removable brass shirt-collar stays.
Construction references only:
https://propercloth.com/products/collar-stay
https://www.charlestyrwhitt.com/intl/3-pack-solid-brass-classic-collar-stiffeners/ACL0056NON.html
Each has a soft spring sweep, tumbled point transitions and a real handling
aperture. Photographic fitting cloth is not saved into either asset format.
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

ASSET="H245";STEM="h245-cedar-point-removable-collar-stays";M=.001;TAU=math.tau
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
def shape_plate(x0,x1,W,z,h,Holes,steps=331,n=29):
    knots=[]
    for cx,a,b,p in Holes:
        knots.extend([cx-a,cx-a+.074,cx-a+.20,cx-a+.44,cx-a+.76,cx-a+1.12,cx,
                      cx+a-1.12,cx+a-.76,cx+a-.44,cx+a-.20,cx+a-.074,cx+a])
    x=np.unique(np.r_[np.linspace(x0,x1,steps),knots])
    xx,xu=np.indices((len(x),n))
    q=(1.-np.cos(np.linspace(0.,np.pi,n)))*.5
    interior=np.zeros(x.shape)
    for cx,a,b,p in Holes:
        s=abs(x-cx)/a
        interior=np.maximum(interior,b*np.maximum(0.,1.-s**p)**(1./p))
        interior[abs(x-(cx-a))<1.e-10]=0.
        interior[abs(x-(cx+a))<1.e-10]=0.
    pos=[]
    f=[];coords=[]
    indices={}
    def put(key,P,u):
        if key not in indices:
            indices[key]=len(pos);pos.append(P);coords.append(u)
        return indices[key]
    I={}
    for side in (-1,1):
        grid=side*(interior[:,None]*(1.-q[None,:])+W(x)[:,None]*q[None,:])
        for j in (-1,1):
            p=stack(np.broadcast_to(x[:,None],grid.shape),grid,z(x[:,None],grid)+j*h(x[:,None],grid))
            a=np.zeros(grid.shape,dtype=np.int32)
            for u in range(len(x)):
                for t in range(n):
                    vv=p[u,t]
                    sid=0 if t==0 and interior[u]<1.e-8 else side
                    a[u,t]=put((j,sid,u,t),tuple(vv),(vv[0]/21.+.5,vv[1]/14.+.5))
            I[side,j]=a
            for u in range(len(x)-1):
                for t in range(n-1):
                    Q=(a[u,t],a[u+1,t],a[u+1,t+1],a[u,t+1])
                    f.append(Q if j*side>0 else Q[::-1])
    for side in (-1,1):
        F=I[side,1];B=I[side,-1]
        for i in range(len(x)-1):
            p=(int(F[i,-1]),int(B[i,-1]),int(B[i+1,-1]),int(F[i+1,-1]))
            f.append(p if side<0 else p[::-1])
    for j in (0,len(x)-1):
        front=list(I[-1,1][j,::-1])+list(I[1,1][j,1:]);back=list(I[-1,-1][j,::-1])+list(I[1,-1][j,1:])
        for i in range(len(front)-1):
            f0=(back[i],back[i+1],front[i+1],front[i])
            f.append(f0[::-1] if j==0 else f0)
    for cx,w,b,power in Holes:
        sl=np.flatnonzero((x>=cx-w-1.e-10)&(x<=cx+w+1.e-10))
        if len(sl)<4:raise ValueError("Not enough aperture stations")
        ids=[(1,i) for i in sl]+[(-1,i) for i in sl[-2:0:-1]]
        F=[int(I[s,1][i,0]) for s,i in ids]
        B=[int(I[s,-1][i,0]) for s,i in ids]
        FF=[np.array(pos[i]) for i in F];BB=[np.array(pos[i]) for i in B]
        loops=[F]
        # A controlled small deburr chamfer on both sides, away from the
        # middle of the hole. The bore itself is a true opening.
        for j,(u,t) in enumerate(((.966,.17),(.951,.36),(.951,.63),(.969,.84))):
            cur=[]
            for i,(top,bot) in enumerate(zip(FF,BB)):
                R=top*(1.-t)+bot*t
                # Keep the X endpoints persistent from face to wall so adjacent
                # dense samples on the aperture's major axis do not fold.
                R[0]=cx+u*(R[0]-cx);R[1]*=u
                cur.append(put(("bore",cx,j,i),tuple(R),(R[0]/21.+.5,R[1]/14.+.5)))
            loops.append(cur)
        loops.append(B)
        for U,V in zip(loops,loops[1:]):
            for i in range(len(U)):
                j=(i+1)%len(U)
                f.append((V[i],V[j],U[j],U[i]))
    v,f=data(np.asarray(pos),f)
    return v,f,np.asarray(coords)


YMIN=-31.60;YMAX=32.42;EY=-25.07;MOUTH=-22.43;SEAT=33.78
def width(y):
    return cubic(y,[YMIN,-31.48,-31.15,-30.74,-29.69,-28.14,-25.19,-21.03,-14.,1.8,12.3,19.15,23.85,27.85,30.76,31.62,32.10,YMAX],
                  [1.80,2.27,2.99,3.62,4.25,4.58,4.61,4.63,4.57,4.49,4.11,3.66,3.05,2.37,1.45,.94,.57,.253])
def camber(y):
    return .169+.395*np.exp(-((y-4.8)/28.3)**2)-.109*np.cos((y+4.0)/44.)
def gauge(y,u):
    return (.438-.078*S((y-23.6)/8.82)-.024*S((-28.-y)/3.6))*(1.-.39*S((abs(u/width(y))-.916)/.084))
def profile():
    def z(y,x):
        r=.049*np.cos(.717*x)*S((y-YMIN)/3.)*S((YMAX-y)/4.)
        f=.028*np.exp(-((y+29.35)/.204)**2)+.025*np.exp(-((y+28.32)/.199)**2)
        return camber(y)+r-f*S((width(y)-abs(x))/.60)
    v,f,u=shape_plate(YMIN,YMAX,width,z,gauge,[(EY,2.267,1.24,2.68)],241,29)
    v,f=data(v[:,[1,0,2]],f)
    mi=[]
    for q in f:
        r=v[list(q[:3])];n=unit(np.cross(r[1]-r[0],r[2]-r[0]))
        mi.append(int(abs(n[2])<.84))
    return (v,f,u),mi
G,MI=profile()
PREFIX={0:"Left",1:"Right"}
def rot(k):
    yaw=(-.180,.217)[k];roll=(0.,.186)[k]
    c,s=np.cos(yaw),np.sin(yaw);u,v=np.cos(roll),np.sin(roll)
    return np.array(((c,-s,0),(s,c,0),(0,0,1)))@np.array(((u,0,v),(0,1,0),(-v,0,u)))
def frame(k):
    R=rot(k);d=float((G[0]@R.T)[:,2].min())
    return R,np.asarray(((-13.60,-1.40,.033-d) if k==0 else (12.91,3.82,.033-d)))
FR={k:frame(k) for k in (0,1)}
def move(k,p,inv=False):
    R,t=FR[k]
    return (np.asarray(p)-t)@R if inv else np.asarray(p)@R.T+t

MATS={
 "face":("Cedar Point / satin warm brass leaf",(.439,.261,.131),.336,.0,"brass"),
 "edge":("Cedar Point / softly polished edge",(.508,.327,.177),.293,.0,"shine"),
}
def design():
    v,f,u=G
    for k in (0,1):yield PREFIX[k]+"_Removable_collar_stay","face",(move(k,v),f,u),MI

def tube(s,x,v):
    n=len(x);v=np.asarray(v).reshape(-1,3);f=[]
    for i in range(len(s)-1):f+=rows(i*n,(i+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return (*data(v,f),stack(v[:,0]/32.+.5,v[:,1]/55.+.5))
def leaf_width(y):
    return cubic(y,[-39.6,-38.1,-34.7,-26.6,-10.7,5.,19.6,35.4,42.3,46.9,48.2],
       [7.2,11.1,16.3,20.6,21.5,20.7,15.7,9.36,5.38,1.91,.55])
def cloth_back(y,x):
    return camber(y)-.803+.248*S((abs(x)-7.8)/12.)*np.cos(y/23.7)
def leaf():
    a=np.arange(72)*TAU/72.;ca=np.cos(a);sa=np.sin(a)
    s=np.linspace(-39.6,48.2,151)
    w=leaf_width(s[:,None])
    x=2.95*np.sin((s[:,None]+29.3)/28.4)+w*np.sign(ca)*abs(ca)**.521
    z=cloth_back(s[:,None],x)-.475+.475*np.sign(sa)*abs(sa)**.54
    v,f,uv=tube(s,a,stack(x,s[:,None]+0.*x,z))
    return move(0,v),f,uv
def mouth_width(y):
    return cubic(y,[MOUTH,-20.6,-18.4,-3.,10.,19.7,27.,30.9,32.55,33.29,SEAT],
       [6.48,6.56,6.57,6.46,6.19,5.65,4.79,3.53,2.77,2.46,2.05])
def pocket_z(y,x):
    w=mouth_width(y);span=S((w-abs(x))/1.12);cap=S((SEAT-y)/.93)
    return cloth_back(y,x)+1.99*span*cap-.097
def cover():
    a=np.arange(68)*TAU/68.;ca=np.cos(a);sa=np.sin(a)
    s=np.unique(np.r_[np.linspace(MOUTH,SEAT,155),MOUTH+.39,MOUTH+.74,SEAT-.79,SEAT-.43])
    x=mouth_width(s[:,None])*np.sign(ca)*abs(ca)**.58
    z=pocket_z(s[:,None],x)+(.24+.085*np.exp(-((s[:,None]+21.81)/.74)**2))*np.sign(sa)*abs(sa)**.54
    v,f,uv=tube(s,a,stack(x,s[:,None]+0.*x,z))
    return move(0,v),f,uv
def sewn():
    V=[];F=[]
    def cord(X,Y,Z,r):
        p=stack(X,Y,Z);t=unit(np.gradient(p,axis=0))
        A=unit(np.cross(t,(0,0,1.)));B=unit(np.cross(t,A))
        a=np.arange(8)*TAU/8.
        P=p[:,None,:]+r*(A[:,None,:]*np.cos(a)[None,:,None]+B[:,None,:]*np.sin(a)[None,:,None])
        v,f,u=tube(p,a,P);n=len(V)
        V.extend(v);F.extend(tuple(n+i for i in q) for q in f)
    for t in (-1,1):
        for b in np.arange(MOUTH+.6,SEAT-1.01,2.03):
            y=b+np.linspace(-.48,.49,8);x=t*(mouth_width(y)-.49)
            z=pocket_z(y,x)+.19+.08*np.sin(np.linspace(0.,np.pi,8))
            cord(x,y,z,.081)
        for b in np.arange(-36.3,46.5,2.91):
            y=b+np.linspace(-.63,.65,8);x=t*(leaf_width(y)-1.35)+2.95*np.sin((y+29.3)/28.4)
            z=cloth_back(y,x)+.058+.076*np.sin(np.linspace(0.,np.pi,8))
            cord(x,y,z,.073)
    for b in np.linspace(-1.92,1.92,12):
        x=b+np.linspace(-.166,.166,8);y=33.16+0.*x
        cord(x,y,pocket_z(y,x)+.229,.073)
    v,f=data(np.asarray(V),F)
    return move(0,v),f,stack(v[:,0]/24.,v[:,1]/36.)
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
    rng=np.random.default_rng(245+len(k))
    if k in ("brass","shine"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .83
        p.inputs["Coat Weight"].default_value=.12
        p.inputs["Coat Roughness"].default_value=.38
        ff=.034*np.cos(TAU*(U*181.+V*4.))+.022*np.cos(TAU*(U*141.+V*3.))
        ff+=.025*np.cos(TAU*(U*33.+V*7.))+.008*rng.standard_normal(U.shape)
    elif k in ("cotton","thread"):
        ff=.115*np.cos(TAU*(U*51.+V*57.))+.075*np.sin(TAU*(63.*V+12.*U))
        ff+=.039*rng.standard_normal(U.shape)
    else:
        ff=.047*np.cos(TAU*(U*77.+V*91.))+.038*rng.standard_normal(U.shape)
    c=np.asarray(c)
    I=img(n+" / original garment-hardware grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.19 if k in ("cotton","thread") else .075
    bump.inputs["Distance"].default_value=.000040
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric brushed metal and rounded edge UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Matching removable sprung brass collar stays, with true rear handling eyes and easing both sides."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["edge"]]
        o=obj(name,g,m,ids)
        o["construction"]="Tumbled flat spring stay with softly eased tip and small machined handling eye."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H245 BUILD COMPLETE",out,flush=True)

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
    r,_,_,_=Q.ray_cast(Vector(tuple(p)),Vector(tuple(d)),L)
    return None if r is None else np.array(tuple(r),dtype=float)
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


def fit_shape(V,B,k):
    dz=np.array((0.,0.,1.));wide=[];th=[];wall=[]
    for y in (-30.2,-19.4,-13.2,-7.0,.4,9.1,15.4,21.8,28.4,31.9):
        w=float(width(y))
        cp=[ray(B,(j*(w+5.),y,camber(y)),(-j,0.,0.),7.) for j in (-1,1)]
        assert all(t is not None for t in cp)
        p=float(cp[1][0]-cp[0][0]);wide.append(p)
        assert abs(p-2*w)<.069,(k,y,p,w)
        for u in (-.96,-.72,0.,.72,.96):
            d=[ray(B,(u*w,y,j*3.3),-j*dz,7.4) for j in (-1,1)]
            assert all(i is not None for i in d)
            (wall if abs(u)>.9 else th).append(float(d[1][2]-d[0][2]))
    assert 9.05<max(wide)<9.35 and 63.92<np.ptp(V[:,1])<64.12
    assert .66<min(th)<max(th)<.92 and max(wall)<.78 and min(wall)>.43
    for a in np.arange(129)*TAU/129.:
        assert ray(B,(.987*np.cos(a),EY+.987*np.sin(a),3.3),-dz,7.) is None,("open handling eye",k,a)
    w=[]
    for u,v in ((1.,0.),(-1.,0.),(0.,1.),(0.,-1.)):
        p=ray(B,(0.,EY,camber(EY)),(u,v,0.),4.)
        assert p is not None
        w.append(float(np.linalg.norm(p-np.array((0.,EY,camber(EY))))))
    assert 2.25<sum(w[:2])<2.47 and 4.16<sum(w[2:])<4.51,(k,w)
    return dict(length_mm=float(np.ptp(V[:,1])),width_mm=max(wide),sheet_thickness_mm=[min(th),max(th)],
        outer_edge_cross_section_mm=[min(wall),max(wall)],clean_retrieval_bore_mm=[sum(w[:2]),sum(w[2:])])

def fit_pocket(V,B,f):
    vl,fl,uv=leaf();vp,fp,uv=cover()
    L=BVHTree.FromPolygons(move(0,vl,True).tolist(),fl,all_triangles=False)
    P=BVHTree.FromPolygons(move(0,vp,True).tolist(),fp,all_triangles=False)
    assert ray(P,(0.,MOUTH-1.,2.5),(0.,0.,-1.),5.) is None
    top=[];bot=[];side=[];checks=0;D=(0.,0.,1.)
    for delta in np.linspace(-48.,0.,9):
        mv=V+np.array((0.,delta,0.))
        if hasattr(L,"overlap"):
            BV=BVHTree.FromPolygons(mv.tolist(),f,all_triangles=False)
            assert not L.overlap(BV) and not P.overlap(BV),("real sewing witness intrusion",delta)
        lo=max(MOUTH+.19,YMIN+delta+.39);hi=YMAX+delta-.24
        for y in np.linspace(lo,hi,19):
            tag=y-delta;w=float(width(tag))
            for x in np.linspace(-.932*w,.932*w,11):
                h=ray(B,(x,tag,3.),(0.,0.,-1.),6.)
                l=ray(B,(x,tag,-3.),D,6.)
                if h is None or l is None:continue
                h1=ray(P,(x,y,-.29),D,7.)
                l1=ray(L,(x,y,2.4),(0.,0.,-1.),6.)
                assert h1 is not None and l1 is not None,(y,x,h1,l1)
                a1,b1=float(h1[2]-h[2]),float(l[2]-l1[2])
                assert a1>.058 and b1>.022,(delta,y,x,a1,b1)
                top.append(a1);bot.append(b1);checks+=1
            c=np.asarray((0.,y,camber(tag)+.075));d=np.array((1.,0.,0.))
            ll=ray(P,c,-d,10.);rr=ray(P,c,d,10.)
            if ll is not None and rr is not None:side.append(float(rr[0]-ll[0]-2*w))
    assert min(side)>.42 and checks>1690,(min(side),checks)
    stop=ray(P,(0.,31.7,camber(32.)-.31),(0.,1.,0.),4.6)
    assert stop is not None and 32.7<stop[1]<33.9,stop
    return dict(mechanical_insertion_positions=9,independent_loaded_surface_probes=checks,
      top_clearance_mm=min(top),bottom_clearance_mm=min(bot),total_side_clearance_mm=min(side),
      blind_pocket_tip_restraint_mm=float(stop[1]-YMAX),exposed_home_tail_mm=MOUTH-YMIN)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==2
    for o in mesh:
        name=o.name.split(".")[0];k=0 if name.startswith("Left_") else 1
        P=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        v=move(k,P,True);f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>125. and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==2
        B=BVHTree.FromPolygons(v.tolist(),f,all_triangles=False);Q[k]=(v,B,f)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,
          "volume_mm3":V,"geometry":fit_shape(v,B,k)}
    r["function"]=fit_pocket(*Q[0])
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H245 AUDIT PASS",mode,raw,flush=True)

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
    if view=="use":
        for part in parts:
            if part.name.startswith("Right_"):
                part.location.x+=.027
                part.location.y+=.004
        d=woven("Studio only / smoky olive woven shirting",(.126,.164,.160),.86,.288,"cotton")
        u=woven("Studio only / pale grey-green sewn collar channel",(.181,.232,.225),.849,.302,"cotton")
        t=woven("Studio only / flax hem thread",(.261,.278,.253),.864,.19,"thread")
        parts=parts+[obj("Studio witness only collar leaf",leaf(),[d]),
                     obj("Studio witness only slip pocket",cover(),[u]),
                     obj("Studio witness only real stitch run",sewn(),[t])]
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    if view=="use":
        for part in parts:
            if part.name.startswith("Right_"):
                bottom=min((part.matrix_world@v.co).z for v in part.data.vertices)
                part.location.z+=.00023-bottom
        bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / smoked olive charcoal fitting stone")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.025,.029,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.069,-.073,.084),1.21,.041,.066,(1.,.934,.866)),
        ("Fine rear rim",(.068,.044,.080),.95,.040,.072,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.049,-.042,.044),.266,.025,.037,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Cedar Point / miniature tailoring fitting")
    o=bpy.data.objects.new("Cedar Point / miniature tailoring fitting",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(k,p):
        C=move(k,p)*M;C[2]+=.00023-z
        return C
    if view=="use":
        C=at(0,(.8,-8.8,.0))
        o.location=Vector(tuple(C+(.060,-.067,.092)));aim(o,C);d.ortho_scale=.112
    elif view=="tips":
        C=at(0,(.2,27.36,.15))
        o.location=Vector(tuple(C+(-.024,.031,.029)));aim(o,C);d.ortho_scale=.041
    elif view=="hero":
        o.location=(.049,-.066,.125);aim(o,(0.,.002,.002));framed(o,parts,size)
    elif view=="back":
        for part in parts:part.rotation_euler.x+=math.pi
        bpy.context.view_layer.update()
        floor=min((part.matrix_world@v.co).z for part in parts for v in part.data.vertices)
        for part in parts:part.location.z+=.00023-floor
        bpy.context.view_layer.update()
        o.location=(-.025,.065,.135);aim(o,(0.,.004,.002));framed(o,parts,size)
    else:
        C=at(0,(.05,-25.2,.20))
        o.location=Vector(tuple(C+(-.021,-.030,.037)));aim(o,C);d.ortho_scale=.044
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
    print("H245 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","tips","use"),nargs="?")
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
