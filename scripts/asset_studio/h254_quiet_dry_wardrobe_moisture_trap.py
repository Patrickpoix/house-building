"""H254 Quiet Dry: a passive refillable wardrobe moisture-trap vessel.
Functional references only; all volumes, details, and styling are original:
https://damprid.com/product/refillable-moisture-absorber-fragrance-free-10-5-oz-tub/
https://damprid.net.au/refillable-moisture-absorber/
Fully modeled air grille, removable perforated basket and open-top liquid
reservoir. Display granules and level liquid are inert photographic witnesses,
not included in the files. No chemical instructions or performance claims.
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

ASSET="H254";STEM="h254_quiet_dry_wardrobe_moisture_trap";M=.001;TAU=math.tau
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

BX=np.linspace(-46.5,46.5,7);BY=np.array((-22.,0.,22.));HY=np.asarray((-29.0,-14.5,0.,14.5,29.0))
HS=np.asarray(((40.0,3.22),(47.0,3.48),(50.0,3.61),(47.0,3.48),(40.0,3.22)))
BODY_TOP=74.0
MATS={
 "tank":("Quiet Dry / smoke-tea translucent collection bowl",(.305,.231,.164),.273,.0,"smoke"),
 "lid":("Quiet Dry / satin pale olive vent canopy",(.244,.313,.231),.501,.0,"lid"),
 "trim":("Quiet Dry / moss-green inlet accents",(.102,.161,.127),.512,.0,"trim"),
 "basket":("Quiet Dry / oat mineral refill basket",(.417,.345,.244),.62,.0,"basket"),
 "dark":("Quiet Dry / graphite silicone foot and stops",(.095,.071,.062),.70,.0,"edge"),
 "tick":("Quiet Dry / softened tan molded sight marks",(.457,.326,.200),.55,.0,"basket"),
}
def rim(a,b,r,n=38):
    cc=((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))
    out=[]
    for k,(x,y) in enumerate(cc):
        t=np.linspace(k*np.pi/2.,(k+1)*np.pi/2.,n)
        c=np.column_stack((x+r*np.cos(t),y+r*np.sin(t)));out.extend(c)
    return np.asarray(out)
def vessel(P,n=38,loop=False):
    V=[];F=[];m=4*n
    for z,a,b,r in P:V.extend(np.column_stack((rim(a,b,r,n),np.full(m,z))))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*m,((i+1)%len(P))*m,m)
    if not loop:F.extend((tuple(range(m)),tuple(range(len(V)-1,len(V)-1-m,-1))))
    v,f=data(V,F);u=stack(v[:,0]/117.+.5,v[:,1]/104.+v[:,2]/122.+.5)
    return v,f,u
def lift(G,p):
    v,f,u=G;return v+np.asarray(p),f,u

def cell_outline(x0,x1,y0,y1,r,edge):
    left,right,bottom,top=edge
    rb=right and bottom;rt=right and top;lt=left and top;lb=left and bottom
    Q=[];N=[]
    def lin(p,q,n,k,first=False,last=True):
        v=np.linspace(p,q,k)[0 if first else 1:None if last else -1]
        Q.extend(v);N.extend([n]*len(v))
    def circ(p,a,b,last=True):
        t=np.linspace(a,b,27)[1:None if last else -1];u=stack(np.cos(t),np.sin(t))
        Q.extend(np.asarray(p)+r*u);N.extend(u)
    lin((x0+(r if lb else 0),y0),(x1-(r if rb else 0),y0),(0.,-float(bottom)),89,True)
    if rb:circ((x1-r,y0+r),-np.pi/2,0.)
    lin((x1,y0+(r if rb else 0)),(x1,y1-(r if rt else 0)),(float(right),0.),39)
    if rt:circ((x1-r,y1-r),0.,np.pi/2.)
    lin((x1-(r if rt else 0),y1),(x0+(r if lt else 0),y1),(0.,float(top)),89)
    if lt:circ((x0+r,y1-r),np.pi/2.,np.pi)
    lin((x0,y1-(r if lt else 0)),(x0,y0+(r if lb else 0)),(-float(left),0.),39,False,lb)
    if lb:circ((x0+r,y0+r),np.pi,1.5*np.pi,False)
    Q=np.asarray(Q);N=np.asarray(N)
    for k,h in ((0,x0),(0,x1),(1,y0),(1,y1)):
        if k==0 and (left if h==x0 else right):
            G=abs(Q[:,0]-h)<1.e-8;N[G,:]=((-1.,0.) if h==x0 else (1.,0.))
        if k==1 and (bottom if h==y0 else top):
            G=abs(Q[:,1]-h)<1.e-8;N[G,:]=((0.,-1.) if h==y0 else (0.,1.))
    return Q,N

def vent_grid(a,b,corner,x,y,rs,z,t,bevel,lip):
    ax=[-a]+[.5*float(i+j) for i,j in zip(x,x[1:])]+[a];ay=[-b]+[.5*float(i+j) for i,j in zip(y,y[1:])]+[b]
    V=[];F=[];store={}
    for j,cy in enumerate(y):
      for i,cx in enumerate(x):
        e=(i==0,i==len(x)-1,j==0,j==len(y)-1)
        x0,x1=ax[i:i+2];y0,y1=ay[j:j+2];C=np.asarray((cx,cy))
        Q,U=cell_outline(x0,x1,y0,y1,corner,e)
        R=np.asarray(rs[j,i],float);D=unit(Q-C)
        S=D/np.linalg.norm(D/R,axis=1,keepdims=True);D0=unit(S/(R*R))
        hole=lambda w:C+S+w*D0
        out=lambda w:Q-w*U
        sides=np.column_stack([np.abs(Q[:,k]-u)<1.e-8 if not ee else np.zeros(len(Q),bool)
                           for k,u,ee in ((0,x0,e[0]),(0,x1,e[1]),(1,y0,e[2]),(1,y1,e[3]))])
        wire=[(-1.,hole(lip)),(-.93,hole(.66*lip)),(-.82,hole(.34*lip)),(-.64,hole(.12*lip)),
          (-.44,hole(0.)),(-.15,hole(0.)),(.19,hole(0.)),(.44,hole(0.)),
          (.64,hole(.12*lip)),(.82,hole(.34*lip)),(.93,hole(.66*lip)),(1.,hole(lip))]
        A=[(1.,hole(lip)*(1.-k)+k*out(bevel)) for k in (.18,.40,.62,.82)]
        RIM=[(1.,out(bevel)),(.88,out(.54*bevel)),(.72,out(.22*bevel)),(.47,out(0.)),
            (-.47,out(0.)),(-.72,out(.22*bevel)),(-.88,out(.54*bevel)),(-1.,out(bevel))]
        B=[(-1.,hole(lip)*(1.-k)+k*out(bevel)) for k in (.82,.62,.40,.18)]
        seq=wire+A+RIM+B;k0=len(wire)+len(A);K=[]
        for w,P in seq:
            L=[]
            for xx,yy in P:
                p=(float(xx),float(yy),float(z+w*t))
                c=tuple(np.round(p,8))
                if c not in store:store[c]=len(V);V.append(p)
                L.append(store[c])
            K.append(L)
        m=len(Q)
        for l in range(len(K)):
            X=K[l];Y=K[(l+1)%len(K)]
            for j0 in range(m):
                j1=(j0+1)%m
                if k0<=l<k0+len(RIM)-1 and (sides[j0]&sides[j1]).any():continue
                F.append((X[j0],Y[j0],Y[j1],X[j1]))
    v,f=data(V,F);return v,f,stack(v[:,0]/121.+.5,v[:,1]/82.+.5)

def reservoir():
    # Continuous wall + closed bottom + real open reservoir rim. A tiny
    # contour lowering on the front-left side creates a usable pouring lip.
    pp=((0.,60.1,38.4,12.1),(.38,62.3,40.,12.8),(1.10,64.2,41.2,13.5),(3.01,65.1,41.95,13.90),
      (5.31,65.5,42.4,14.1),(12.6,66.17,43.04,14.34),(22.6,67.23,44.03,14.64),(39.4,68.93,45.55,15.12),
      (54.1,70.37,46.85,15.56),(66.11,71.86,48.25,16.03),(70.80,72.38,48.70,16.23),
      (71.87,72.89,49.12,16.39),(73.25,73.22,49.38,16.58),(74.,72.68,48.97,16.58),
      (74.,70.37,46.54,15.32),(73.59,69.64,45.96,14.94),(72.65,69.37,45.65,14.69),
      (70.8,69.40,45.61,14.72),(65.14,68.85,45.15,14.34),(53.83,67.48,43.97,14.22),
      (39.35,66.10,42.76,13.83),(22.55,64.45,41.19,13.34),(12.51,63.33,40.14,12.97),
      (8.12,62.78,39.52,12.76),(5.26,61.47,38.22,12.14),(4.26,59.21,36.13,11.54),
      (3.83,54.52,32.98,10.2))
    v,f,u=vessel(pp,44)
    d=1.46*S((v[:,2]-70.9)/3.)*np.exp(-((v[:,0]+44.1)/10.9)**2)*S((-v[:,1]-41.7)/3.0)
    v=v.copy();v[:,2]-=d
    return v,f,u
def basket_base():
    r=np.empty((len(BY),len(BX),2));r[:]=(2.41,2.41)
    return vent_grid(62.00,39.66,13.55,BX,BY,r,72.27,1.45,.68,.52)
def basket():
    pp=((71.80,62.35,40.05,13.59),(73.13,62.81,40.40,13.81),(73.89,63.03,40.76,14.10),
        (74.16,63.41,41.06,14.15),(74.16,71.58,47.30,16.26),(74.42,71.83,47.57,16.36),
        (75.05,71.98,47.76,16.39),(76.39,71.75,47.48,16.36),(77.19,70.96,46.66,16.17),
        (77.48,66.07,42.92,15.10),(78.21,64.82,42.34,14.51),(91.04,64.05,42.32,14.43),
        (95.60,63.97,42.32,14.42),(96.02,63.50,41.83,14.31),(96.02,62.59,40.96,13.97),
        (95.75,62.06,40.38,13.68),(92.84,61.85,40.10,13.64),(81.17,61.48,39.78,13.39),
        (75.31,60.96,39.24,13.11),(73.05,61.41,39.38,13.28),(71.80,61.53,39.27,13.35))
    return vessel(pp,40,True)
def cover():
    pp=((76.85,73.75,49.38,16.68),(77.17,74.12,49.75,16.83),(78.42,74.38,50.02,17.02),
        (81.84,74.31,49.91,17.16),(85.25,73.73,49.37,17.16),(90.62,72.81,48.56,17.06),
        (97.34,71.07,46.81,16.56),(104.81,68.93,45.02,15.96),(109.81,67.91,43.96,15.39),
        (114.71,67.16,43.12,14.51),(117.54,66.71,42.66,14.18),(118.86,66.37,42.30,14.06),
        (119.04,65.06,41.14,13.52),(118.77,64.66,40.93,13.24),(117.47,64.90,41.12,13.48),
        (114.12,65.44,41.52,13.79),(109.44,66.03,42.36,14.01),(104.37,67.15,43.26,14.59),
        (97.23,69.14,44.88,15.21),(90.42,71.00,46.61,15.59),(84.78,72.05,47.50,15.82),
        (80.45,72.19,47.63,16.05),(77.60,72.26,47.77,16.18),(76.85,72.54,47.94,16.23))
    return vessel(pp,44,True)
def cover_top():
    return vent_grid(66.23,42.21,14.02,np.array((0.,)),HY,HS[:,None,:],119.13,1.66,.84,.64)
def pads():
    P=((-1.30,8.05,6.02,2.8),(-1.28,9.1,6.81,3.16),(-.91,9.38,7.10,3.20),
       (-.24,9.63,7.31,3.40),(.44,9.16,7.09,3.37),(.61,8.21,6.54,3.18))
    a=[]
    for x in (-47.,47.):
        for y in (-24.3,24.3):a.append(lift(vessel(P,24),(x,y,0.)))
    v,f=data(*concat([(v,f) for v,f,u in a]))
    return v,f,np.vstack([u for v,f,u in a])
def draw_ticks():
    V=[]
    for i,(z,b) in enumerate(((23.,44.02),(36.4,45.20),(49.8,46.43),(62.7,47.70))):
        P=((z-.64,5.55+.8*i,.86,.62),(z-.46,6.31+.8*i,1.07,.83),
           (z+.45,6.31+.8*i,1.07,.83),(z+.64,5.55+.8*i,.86,.62))
        V.append(lift(vessel(P,21),(41.0,-b+.15,0.)))
    v,f=concat([(v,f) for v,f,u in V])
    return v,f,np.vstack([u for v,f,u in V])
def grip(side):
    # Definite linen-textured squeeze lands on the lid, independent of the
    # liquid line and small enough not to block any of the air slots.
    P=((81.60,1.84,8.22,1.65),(82.14,2.13,11.69,2.05),(83.42,2.28,13.07,2.18),
       (86.57,2.29,13.40,2.25),(89.11,2.11,12.76,2.02),(90.41,1.68,11.12,1.58), (90.68,1.17,9.01,1.08))
    v,f,u=vessel(P,25)
    v[:,0]=side*(v[:,0]+73.13-.166*(v[:,2]-83.))
    v,f=data(v,f);return v,f,u
def design():
    yield "Reservoir_clear_open_liquid_catchment","tank",reservoir(),None
    yield "Refill_removable_open_basket_wall","basket",basket(),None
    yield "Refill_basket_true_drain_grid","basket",basket_base(),None
    yield "Cover_removable_tapered_air_hood","lid",cover(),None
    yield "Cover_five_real_rounded_vent_slots","lid",cover_top(),None
    yield "Cover_Left_finger_squeeze_land","trim",grip(-1),None
    yield "Cover_Right_finger_squeeze_land","trim",grip(1),None
    yield "Reservoir_four_soft_non_slip_feet","dark",pads(),None
    yield "Reservoir_molded_raised_level_ticks","tick",draw_ticks(),None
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
    if k in ("smoke","water"):
        p.inputs["Transmission Weight"].default_value=.76 if k=="smoke" else .62
        p.inputs["IOR"].default_value=1.451 if k=="smoke" else 1.333
        p.inputs["Coat Weight"].default_value=.092 if k=="smoke" else .01
        return m
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="brass":
        p.inputs["Metallic"].default_value=.78;p.inputs["Coat Weight"].default_value=.092
        micro+=.037*np.cos(TAU*(U*116+V*3.))
    elif k=="alder" or k=="wood":
        phase=TAU*(U*32.+.13*np.sin(TAU*(V*1.72+U*.15)))
        micro+=.152*np.cos(phase)+.064*np.cos(phase*2.81)+.039*np.cos(TAU*(U*97.+V*6.))
    elif k=="rubber":
        micro+=.077*np.cos(TAU*(U*112.+V*14.))+.055*np.cos(TAU*V*157.)
    elif k=="silk":
        p.inputs["Sheen Weight"].default_value=.38
        micro+=.067*np.cos(TAU*(U*90.+V*86.))+.048*np.cos(TAU*(U*108.-V*54.))
        micro+=.165*np.exp(-((U-.077)/.025)**2)+.165*np.exp(-((U-.923)/.025)**2)
    elif k=="shirt":
        micro+=.100*np.cos(TAU*(U*77.+V*19.))*np.cos(TAU*V*59.)+.052*np.cos(TAU*U*64.)
    else:
        freckles=rng.standard_normal(U.shape)
        micro+=.043*np.cos(TAU*U*51.)*np.cos(TAU*V*47.)+.030*np.sin(TAU*(U*19.+V*37.))
        micro-=.080*np.maximum(0.,freckles-1.46)
    c=np.asarray(c)
    I=img(n+" / original molded material grain",c[None,None,:]*(1.+micro[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.148 if k in ("base","leaf","tpe","shirt") else .066
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Quiet Dry / metric molded grain, vents and translucent tank UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Assembled wardrobe moisture trap: lift-off air cover and refill basket over a real open catchment."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if name.startswith("Cover_"):o["service_part"]="Lift-off ventilating hood, separate from refill tank"
        if name.startswith("Refill_"):o["service_part"]="Detachable refill basket and draining support"
        if name.startswith("Reservoir_clear"):o["service_part"]="Open-top catchment with integral closed floor; display water is not exported"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H254 BUILD COMPLETE",out,flush=True)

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


def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def triangles(v,f):
    return v[np.asarray([(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)])]
def cut(T,h,axis):
    # Exact line segments formed by the evaluated triangles, in the order of
    # the two remaining axes. Broad phase only culls triangles that cannot cut.
    T=T[(T[:,:,axis].min(axis=1)<h)&(T[:,:,axis].max(axis=1)>h)]
    if not len(T):return np.empty((0,2,2))
    oth=[i for i in range(3) if i!=axis]
    out=[];rows0=[[] for _ in range(len(T))]
    for i,j in ((0,1),(1,2),(2,0)):
        l=T[:,i];r=T[:,j];good=(l[:,axis]<h)!=(r[:,axis]<h);l=l[good];r=r[good]
        p=l+(r-l)*((h-l[:,axis])/(r[:,axis]-l[:,axis]))[:,None]
        for j,q in zip(np.flatnonzero(good),p[:,oth]):rows0[j].append(q)
    for R in rows0:
        if len(R)==2 and np.linalg.norm(R[0]-R[1])>1.e-7:out.append(R)
    return np.asarray(out).reshape((-1,2,2))
def line(Q,a):
    q=Q[(Q[:,0,0]<a)!=(Q[:,1,0]<a)]
    if not len(q):return np.array([])
    T=q[:,0,1]+(q[:,1,1]-q[:,0,1])*(a-q[:,0,0])/(q[:,1,0]-q[:,0,0])
    return np.unique(np.round(T,7))
def point_dist(A,p):
    d=A[:,1]-A[:,0];q=np.asarray(p)-A[:,0]
    t=np.clip(np.sum(q*d,axis=1)/np.sum(d*d,axis=1),0.,1.)
    return float(np.linalg.norm(q-t[:,None]*d,axis=1).min())
def segment_cross(A,B):
    if not len(A) or not len(B):return False
    ao=A.min(axis=1);ah=A.max(axis=1);bo=B.min(axis=1);bh=B.max(axis=1)
    if np.any(np.maximum(ao.min(axis=0),bo.min(axis=0))>np.minimum(ah.max(axis=0),bh.max(axis=0))+1.e-7):
        return False
    for jj,(b,c) in enumerate(B):
        q=np.logical_and(ao<=bh[jj]+1.e-7,ah>=bo[jj]-1.e-7).all(axis=1)
        if not q.any():continue
        a=A[q,0];a1=A[q,1];j=a1-a;k=c-b
        x1=cross2(j,b-a);x2=cross2(j,c-a)
        y1=cross2(k,a-b);y2=cross2(k,a1-b)
        if np.any((x1*x2< -1.e-9)&(y1*y2< -1.e-9)):return True
    return False
def radial(Q,c,d,outer=False):
    e=Q[:,1]-Q[:,0];S=cross2(d,e);good=abs(S)>1.e-9
    D=Q[good,0]-c
    t=cross2(D,e[good])/S[good];u=cross2(D,d)/S[good]
    hit=t[(t>1.e-7)&(u>=-1.e-7)&(u<=1.+1.e-7)]
    return None if not len(hit) else float(hit.max() if outer else hit.min())
def gaps(A,B,c,n,lo,hi,label,details,outer=False):
    assert len(A)>8 and len(B)>8,("empty fit section",label,details)
    rs=[]
    for a in (np.arange(n)+.371)*TAU/n:
        d=np.asarray((np.cos(a),np.sin(a)))
        h=radial(A,c,d);b=radial(B,c,d,outer)
        assert h is not None and b is not None,(label,details,float(a),h,b)
        q=h-b
        assert lo<q<hi,(label,details,float(a),q,h,b)
        rs.append(q)
    return rs
class Columns:
    """Exact vertical support query over real triangles, with a 2D bin index."""
    def __init__(self,T,S):
        S=np.asarray(S,dtype=float);self.S=S
        P=T[:,0];U=T[:,1]-P;V=T[:,2]-P
        d=cross2(U[:,:2],V[:,:2]);g=abs(d)>1.e-10
        self.P=P[g];self.U=U[g];self.V=V[g];self.d=d[g]
        Q=T[g,:,:2]
        L=np.floor((Q.min(axis=1)-1.e-7)/S).astype(int);H=np.floor((Q.max(axis=1)+1.e-7)/S).astype(int)
        self.bins={}
        for k,(a,b) in enumerate(zip(L,H)):
            for i in range(a[0],b[0]+1):
                for j in range(a[1],b[1]+1):self.bins.setdefault((i,j),[]).append(k)
        self.bins={k:np.asarray(v,dtype=int) for k,v in self.bins.items()}
    def hits(self,xy,lo,hi):
        p=np.asarray(xy);key=tuple(np.floor(p/self.S).astype(int));i=self.bins.get(key)
        if i is None:return np.empty(0)
        a=self.P[i];u=self.U[i];v=self.V[i];D=self.d[i];x=p-a[:,:2]
        U=cross2(x,v[:,:2])/D;V=cross2(u[:,:2],x)/D
        Z=a[:,2]+U*u[:,2]+V*v[:,2]
        m=(U>=-2.e-8)&(V>=-2.e-8)&(U+V<=1.+2.e-8)&(Z>=lo)&(Z<=hi)
        return np.unique(np.round(Z[m],8))

def cap_sections(T,z,centers,radii,n,edge,mark):
    reports=[];count=0
    for zz in z:
        R=cut(T,zz,2)
        for c,rr in zip(centers,radii):
            cc=np.asarray(c);r0=np.asarray(rr)
            nearby=R[((abs(R[:,:,0]-cc[0])<r0[0]+3.2)&(abs(R[:,:,1]-cc[1])<r0[1]+3.2)).all(axis=1)]
            assert len(nearby)>8,(mark,zz,c,len(nearby))
            for t in (np.arange(n)+.392)*TAU/n:
                d=np.array((np.cos(t),np.sin(t)))
                theoretical=1./np.sqrt(np.sum((d/r0)**2));x=radial(nearby,cc,d)
                assert x is not None,(mark,zz,c,rr,float(t),theoretical)
                # Eased elliptical slots are specified in wall-normal relief,
                # not radial millimetres; a shallow direction magnifies the
                # radial change. Solve the nearest point on the nominal ellipse.
                p=d*x;a=float(np.arctan2(p[1]/r0[1],p[0]/r0[0]))
                for _ in range(22):
                    u=r0*np.array((np.cos(a),np.sin(a)));v=r0*np.array((-np.sin(a),np.cos(a)))
                    d0=float(v@v-(u-p)@u)
                    if abs(d0)>1.e-9:a-=float(np.clip((u-p)@v/d0,-.31,.31))
                E=r0*np.asarray((np.cos(a),np.sin(a)))
                relief=float(np.sign(np.sum((p/r0)**2)-1.)*np.linalg.norm(E-p))
                assert -.091<relief<edge,(mark,zz,c,rr,float(t),theoretical,x,relief)
                if abs(zz-(119.13 if mark=="top slot" else 72.27))<.55:
                    assert abs(relief)<.069,(mark,zz,c,rr,float(t),relief,"true full throat")
                reports.append(relief);count+=1
    return count,[min(reports),max(reports)]

def mechanics(Q):
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    R=V("Reservoir_clear_open_liquid_catchment");TR=T("Reservoir_clear_open_liquid_catchment")
    D=T("Refill_basket_true_drain_grid");B=T("Refill_removable_open_basket_wall")
    C=T("Cover_removable_tapered_air_hood");L=T("Cover_five_real_rounded_vent_slots")
    Th=V("Cover_removable_tapered_air_hood");Tb=V("Refill_removable_open_basket_wall")
    v=np.vstack([p[0] for p in Q.values()])
    dims=np.ptp(v,axis=0)
    assert 150.69<dims[0]<150.93 and 99.99<dims[1]<100.11 and 122.05<dims[2]<122.16,dims
    shall=np.asarray((0.,0.));directions=(np.arange(79)+.414)*TAU/79.
    thick=[];buttress=[];areas=[];floor=[];C0=Columns(TR,(4.5,4.1))
    for z in (5.77,9.16,14.14,20.4,28.11,35.88,43.59,51.47,58.92,65.88,70.13):
        P=cut(TR,z,2);d=stack(np.cos(directions),np.sin(directions));st=[];ed=[]
        for u in d:
            a=radial(P,shall,u);b=radial(P,shall,u,True)
            limit=7.86 if z<10.0 else 5.42
            assert a is not None and b is not None and 2.36<b-a<limit,(z,u,a,b)
            st.append(a);ed.append(b-a)
        if z<10.0:buttress.extend(ed)
        else:thick.extend(ed)
        X=d*np.asarray(st)[:,None]
        A=.5*abs(cross2(X,np.roll(X,-1,axis=0)).sum())
        areas.append((z,A))
    content=float(sum((y[0]-x[0])*.5*(x[1]+y[1]) for x,y in zip(areas,areas[1:]))/1000.)
    assert 618.<content<806.,(content,areas)
    Q0=Columns(D,(3.4,3.1));Q1=Columns(L,(4.6,3.4));vent=[];drain=[];probes=0
    for j,y in enumerate(HY):
        for x in (-.83*HS[j,0],-.51*HS[j,0],-.23*HS[j,0],.13*HS[j,0],.44*HS[j,0],.72*HS[j,0]):
            for offsets in (-.9,-.41,.037,.521,1.11):
                h=Q1.hits((x,y+offsets),116.7,121.4)
                assert not len(h),(j,y,x,offsets,h.tolist(),"true unobstructed cover vent")
                vent.append((x,y+offsets))
    for x in BX:
        for y in BY:
            for u in ((0.,0.),(.81,.62),(-.76,.63),(.85,-.74),(-.66,-.77),(1.42,0.),(0.,-1.41),(-1.44,0.),(0.,1.38)):
                P=np.array((x,y))+np.asarray(u)
                h=Q0.hits(P,70.5,74.1)
                assert not len(h),(x,y,u,h.tolist(),"true tray drain through-path")
                S=C0.hits(P,-.15,75.0)
                assert len(S)==2 and abs(S[0])<.022 and 3.80<S[1]<4.28,(x,y,u,S.tolist(),"sealed collecting floor below drain")
                drain.append(P.tolist());floor.append(S[1]-S[0])
    v1,c0=cap_sections(L,(117.64,118.41,119.11,119.97,120.65),[(0.,j) for j in HY],HS,53,.62,"top slot")
    v2,c1=cap_sections(D,(71.05,71.58,72.24,72.86,73.46),[(x,y) for y in BY for x in BX],
                        np.full((len(BX)*len(BY),2),2.41),31,.54,"drain hole")
    cases=[];lid_gap=[];basket_gap=[]
    for u in (0.,.54,1.8,3.72,6.75,10.5,14.7):
        lo=max(Tb[:,2].min(),Th[:,2].min()+u);hi=min(Tb[:,2].max(),Th[:,2].max()+u)
        if hi<=lo+.12:continue
        cut0=[]
        for zz in lo+(hi-lo)*np.asarray((.11,.283,.52,.767,.902)):
            P=cut(C,zz-u,2);S=cut(B,zz,2)
            assert len(P)>20 and len(S)>20
            for q in (np.arange(39)+.357)*TAU/39.:
                d=np.array((np.cos(q),np.sin(q)))
                b=radial(P,shall,d);a=radial(S,shall,d,True)
                assert a is not None and b is not None and b-a>.20,(u,zz,float(q),a,b,"hood lift bore clearance")
                cut0.append(b-a);probes+=1
            assert not segment_cross(P,S),(u,zz,"hood collides during removal")
        cases.append(dict(hood_lift_mm=u,smallest_inner_lip_clearance_mm=min(cut0)))
        lid_gap.extend(cut0)
    for u in (0.,.215,.443):
        z0=max(R[:,2].min()+1.,Tb[:,2].min()+u);z1=72.37
        assert z1>z0+.10
        for z in np.linspace(z0+.062,z1-.053,6):
            P=cut(TR,z,2);S=cut(B,z-u,2)
            for q in (np.arange(35)+.417)*TAU/35.:
                d=np.array((np.cos(q),np.sin(q)));b=radial(P,shall,d);a=radial(S,shall,d,True)
                assert a is not None and b is not None and b-a>3.45,(z,u,float(q),a,b)
                basket_gap.append(b-a);probes+=1
            assert not segment_cross(P,S),(u,z,"basket collides during initial extraction")
    for q in (T("Reservoir_four_soft_non_slip_feet"),):
        s=cut(q,-1.298,2)
        assert len(s)>170
        assert (s.reshape((-1,2)).max(axis=0)-s.reshape((-1,2)).min(axis=0)>np.array((108.,59.))).all()
    return dict(neutral_model_dimensions_mm=dims.tolist(),true_vent_slot_count=5,true_drain_hole_count=21,
       direct_open_top_vent_columns=len(vent),direct_drain_to_sealed_sump_columns=len(drain),
       vent_section_radius_probes=v1,vent_profile_delta_mm=c0,drain_section_radius_probes=v2,drain_profile_delta_mm=c1,
       floor_thickness_mm=[min(floor),max(floor)],reservoir_wall_thickness_mm=[min(thick),max(thick)],
       reinforced_bottom_corner_radial_mm=[min(buttress),max(buttress)],
       inspected_cavity_segment_volume_ml=content,refill_vertical_clearance_samples=cases,
       cover_minimum_extract_clearance_mm=min(lid_gap),basket_minimum_initial_extract_clearance_mm=min(basket_gap),
       total_measured_overlap_free_reassembly_sections=probes)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==9
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);w=normals(v,f);vv=vol(v,f)
        assert q==w==0 and vv>60. and np.isfinite(v).all(),(n,q,w,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];T0=v[np.asarray(t)]
        else:T0=triangles(v,f)
        Q[n]=(v,T0);A[n]=dict(vertices=len(v),faces=len(f),open_edges=q,opposed_edge_errors=w,volume_mm3=vv,
           span_mm=np.ptp(v,axis=0).tolist(),material=k)
    r=dict(asset=ASSET,format=mode,parts=A,passive_air_and_drain_mechanics=mechanics(Q),blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H254 AUDIT PASS",mode,raw,flush=True)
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




def demonstration_liquid():
    # A photographic colored water proxy with a small meniscus. It is not
    # exported and does not represent any specified brine concentration.
    return vessel(((5.45,60.00,37.4,12.00),(7.42,61.96,38.66,12.52),
                   (16.4,62.87,39.78,12.87),(24.,63.81,40.41,13.03),(26.2,64.05,40.60,13.09),
                   (26.82,63.99,40.57,13.07),(26.42,62.43,39.35,12.65),(26.35,56.16,34.21,11.54)),43)
def demo_beads(which):
    rng=np.random.default_rng(2546);V=[];F=[]
    a=np.arange(19)*TAU/19.;T=np.linspace(-1.39,1.39,10)
    N=len(a);count=0
    for k,y in enumerate(np.linspace(-31.,31.,9)):
        for j,x in enumerate(np.linspace(-53.4,53.4,14)):
            u=float(rng.random())
            if abs(y)>24. and abs(x)>46.4:continue
            x0=x+rng.uniform(-1.10,1.10);y0=y+rng.uniform(-1.0,1.0)
            sx,sy,sz=rng.uniform((2.60,2.50,2.30),(3.95,3.96,3.97))
            if (u<.72)!=which:continue
            A=[];faces=[];phi=float(rng.uniform(0.,TAU));G=rng.uniform(.63,1.19)
            z=73.70+sz*.995
            for t in T:
                r=1.+.069*np.cos(3.*a+phi)*np.cos(t)+.031*np.sin(5.*a+G+3.4*t)
                A.extend(stack(x0+sx*r*np.cos(t)*np.cos(a),y0+sy*r*np.cos(t)*np.sin(a),z+sz*np.sin(t)+.28*np.cos(a+phi)*np.cos(t)))
            for i in range(len(T)-1):faces+=rows(i*N,(i+1)*N,N)
            faces.extend((tuple(range(N)),tuple(range(len(A)-1,len(A)-1-N,-1))))
            A,faces=data(A,faces);i=len(V);V.extend(A);F.extend(tuple(i+x for x in q) for q in faces)
            count+=1
    v,f=data(V,F);return v,f,stack(v[:,0]/90.+.5,v[:,1]/55.+.5)

def cover_delta(n,v):
    if n.startswith("Cover_"):
        if v=="use":return np.asarray((174.,7.3,-78.15))
        if v=="exploded":return np.asarray((0.,0.,117.))
    if n.startswith("Refill_") and v=="exploded":
        return np.asarray((0.,0.,53.))
    return np.zeros(3)
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    for o in parts:o.location=Vector(tuple(np.asarray(tuple(o.location))+cover_delta(o.name,view)*M))
    if view in ("use","level","exploded"):
        water=woven("Presentation only / faint steel-tea liquid level proxy",(.182,.245,.197),.235,0.,"water")
        props.append(obj("Stage only / water level inside true reservoir",demonstration_liquid(),[water]))
    if view in ("use","exploded"):
        k=np.asarray((0.,0.,53. if view=="exploded" else 0.))
        for which,n,c in ((True,"chalky mineral grains",(.478,.402,.303)),(False,"warm lime-white grains",(.565,.507,.399))):
            m=woven("Presentation only / inert "+n,c,.607,.0,"basket");g=lift(demo_beads(which),k)
            props.append(obj("Stage only / "+n+" retained by perforated basket",g,[m]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.0,location=(0.,0.,-.001335))
    stage=bpy.data.materials.new("Stage only / warm graphite closet shelf")
    stage.diffuse_color=(.019,.014,.017,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.027,.018,.020,1.);p.inputs["Roughness"].default_value=.91
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1540.;b.inputs["Strength"].default_value=.15;b.inputs["Distance"].default_value=.00015
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Long warm side key",(-.179,-.186,.235),11.4,.090,.161,(1.,.928,.832)),
        ("Tea wall transmission card",(.094,.137,.139),8.9,.081,.126,(1.,.894,.782)),
        ("Neutral low glaze fill",(.141,-.151,.131),4.48,.061,.107,(.891,.951,1.)),
        ("Quiet cap rim",(.073,.052,.289),6.5,.087,.152,(1.,.951,.865)),
    )
    q=(.044,0.,.075) if view=="use" else (0.,0.,.082)
    for name,pos,e,w,h,col in lights:
        d0=bpy.data.lights.new(name,"AREA");d0.shape="RECTANGLE";d0.energy=e;d0.size=w;d0.size_y=h;d0.color=col
        o=bpy.data.objects.new(name,d0);s.collection.objects.link(o);o.location=pos;aim(o,q)
    w=bpy.data.worlds.new("Stage only / muted olive gallery environment");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.395,.371,.381,1.)
    p.inputs["Strength"].default_value=.11
    d=bpy.data.cameras.new("Quiet Dry / serviceable wardrobe trap portrait");d.type="ORTHO";d.clip_start=.002;d.clip_end=7.
    o=bpy.data.objects.new("Quiet Dry / serviceable wardrobe trap portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.239,-.357,.261);aim(o,(0.,0.,.062));framed(o,parts,size)
    elif view=="back":
        o.location=(-.298,.345,.224);aim(o,(0.,0.,.062));framed(o,parts,size)
    elif view=="use":
        o.location=(.240,-.420,.320);aim(o,(.083,0.,.056));framed(o,parts+props,size)
    elif view=="exploded":
        o.location=(.264,-.418,.347);aim(o,(0.,0.,.143));framed(o,parts+props,size)
    elif view=="level":
        C=np.asarray((.018,-.005,.035));o.location=Vector(tuple(C+(.152,-.303,.057)))
        aim(o,C);d.ortho_scale=.190
    else:
        C=np.asarray((.008,.006,.113));o.location=Vector(tuple(C+(.152,-.198,.157)))
        aim(o,C);d.ortho_scale=.179
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.transmission_bounces=9;s.cycles.max_bounces=12;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.47
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H254 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","use","exploded","level"),nargs="?")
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
