"""H278 Summer Umber: original configurable bed-leg riser visualization.
Category references only, no copying or ratings:
https://www.utopiahomeon.com/product/utopia-bedding-adjustable-bed-furniture-risers-elevation-in-heights-3-5-or-8-inch-heavy-duty-risers-for-beds-supports-up-to-1300-lbs-set-of-4-riser-whiteblack/
https://www.pbteen.com/products/bed-risers/
An ash plinth with a true blind recessed receiver and one removable clay
insert height module. No real furniture compatibility, safety, assembly,
material load or installation assertions; the bed is photo context only.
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
import numpy as np

ASSET="H278";STEM="h278_summer_umber_bed_foot_riser";M=.001;TAU=math.tau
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






def sh(P,C=(0.,0.,0.),n=132,e=.32,axis=2,loop=False,UV="side"):
    a=np.arange(n)*TAU/n;dx=np.sign(np.cos(a))*abs(np.cos(a))**e;dy=np.sign(np.sin(a))*abs(np.sin(a))**e
    v=[];f=[]
    for z,rx,ry in P:
        x=dx*rx;y=dy*ry;a0=z+0.*x
        v.extend(stack(x,y,a0) if axis==2 else stack(x,a0,y) if axis==1 else stack(a0,x,y))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(np.asarray(v)+np.asarray(C),f)
    J=stack((V[:,0]+347.)/77.,(V[:,2]+V[:,1]*.73)/79.)
    return V,F,J
def tube(P,main=(0.,1.,0.),path_n=105,n=30,loop=False):
    P=np.asarray(P,float)
    if not loop and path_n:
        t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
        X=np.linspace(0,t[-1],path_n)
        P=stack(*(cubic(X,t,P[:,i]) for i in range(5)))
    T=unit((np.roll(P[:,:3],-1,axis=0)-np.roll(P[:,:3],1,axis=0)) if loop else np.gradient(P[:,:3],axis=0))
    A=unit(np.cross(T,np.asarray(main,float)));B=unit(np.cross(T,A))
    assert np.linalg.norm(A,axis=1).min()>.9
    a=np.arange(n)*TAU/n
    v=(P[:,None,:3]+P[:,None,3,None]*np.cos(a)[None,:,None]*A[:,None,:]+P[:,None,4,None]*np.sin(a)[None,:,None]*B[:,None,:]).reshape(-1,3)
    f=[]
    for i in range(len(P) if loop else len(P)-1):f+=rows(i*n,((i+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    v,f=data(v,f)
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
    return v,f,stack(np.tile(np.arange(n)/n,len(P)),np.repeat(length/91.,n))
def disc(p,C=(0.,0.,0.),n=96,axis=2,loop=False,e=1.):
    return sh([(h,x,x if len(q)==2 else q[2]) for q in p for h,x in [q[:2]]],C,n,e,axis,loop)
def oval(C,R,e=.54,axis=2,n=78):
    h=np.linspace(-1.53,1.53,25)
    return disc(np.c_[R[2]*np.sin(h),R[0]*np.cos(h),R[1]*np.cos(h)],C,n,axis,False,e)

RX=1047.0;RY=1186.0;FX=1061.4;FY=1203.8;RAILZ=2301.2;NETZ=2273.5
KEY="Open Entry"


PX=235.4;PZ=208.2;HY=117.2;FOLD=math.radians(92.)

PX=653.3;PY=292.9;LIFT=76.0
QYA=-135.0;QYB=109.0;QZA=400.2;QZB=399.4

F=-153.22;B=159.42;AZ=-.374;Z0=-109.6;Z1=134.9
W0=((F,26.7),(-151.23,47.2),(-146.82,69.4),(-138.0,83.4),(-122.3,94.42),(-94.71,106.9),(-66.9,116.3),
     (-39.4,122.49),(-8.2,125.87),(28.3,125.9),(61.4,124.44),(92.3,119.03),(117.8,112.68),
     (134.1,104.63),(147.3,91.43),(155.1,72.78),(158.15,59.21),(B,44.71))
ZUP=((F,9.91),(-151.23,11.76),(-146.82,13.63),(-138.0,15.44),(-122.3,20.32),(-94.71,26.93),
     (-66.9,34.62),(-39.4,43.41),(-8.2,53.28),(28.3,66.36),(61.4,79.5),(92.3,91.38),(117.8,101.7),
     (134.1,107.89),(147.3,110.54),(155.1,108.34),(158.15,105.36),(B,102.13))

BASEANGLE=math.radians(49.0);C0=math.cos(BASEANGLE);S0=math.sin(BASEANGLE)
FRAME=np.asarray(((1.,0.,0.),(0.,C0,-S0),(0.,S0,C0)))
ORIGIN=np.asarray((0.,-7.91,143.39))
NV=14.84;PV=113.65;TURN=math.radians(-98.0);FINISH=math.radians(-168.)
PVEC=ORIGIN+FRAME@np.asarray((0.,PV,NV))

PY=67.1;PZ=14.34

RX=255.7;CURV=628.0

LOW_Z=51.61;HIGH_Z=96.89
MATS={
 "ash":("Summer Umber / toasted pale maple diagonally softened block",(.382,.253,.149),.557,.0,"wood"),
 "clay":("Summer Umber / warm earthy ceramic-like visual extension",(.327,.161,.105),.653,.0,"stone"),
 "soft":("Summer Umber / warm slate felt sole grip",(.107,.080,.052),.82,.19,"rubber"),
 "cork":("Summer Umber / roasted cork well insert",(.252,.163,.094),.839,.24,"wood"),
 "bronze":("Summer Umber / soft bronze shadow lip",(.293,.211,.133),.474,.0,"bronze"),
 "dark":("Summer Umber / earthy coffee gasket",(.129,.085,.061),.834,.0,"rubber"),
}
def part(P,C=(0.,0.,0.),n=132,e=.426,loop=False):
    a=np.arange(n)*TAU/n;co=np.sign(np.cos(a))*abs(np.cos(a))**e;si=np.sign(np.sin(a))*abs(np.sin(a))**e
    V=[];F=[]
    for q in P:
        z,rx,ry=q[:3]; amp=q[3] if len(q)>3 else 0.
        g=(1.+amp*np.cos(4.0*a+.007*z)+.19*amp*np.cos(8.*a))
        V.extend(stack(rx*co*g,ry*si*g,z+0.*co))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*n,((i+1)%len(P))*n,n)
    if not loop:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(np.asarray(V)+np.asarray(C),F)
    return v,f,stack((v[:,0]+.31*v[:,2])/93.,(v[:,1]+.45*v[:,2])/117.)
def lower_well():
    P=((3.06,49.88,47.25,.028),(3.39,53.7,50.34,.027),(4.91,55.59,52.94,.021),(8.28,57.34,54.92,.018),
       (15.32,57.39,55.01,.015),(19.33,56.22,53.73,.017),(28.01,54.21,51.72,.019),
       (40.11,51.86,49.53,.022),(53.18,50.07,48.35,.022),(61.69,49.32,47.71,.020),
       (64.95,48.88,47.45,.020),(65.86,47.11,45.17,.018),(66.30,42.22,39.61,.009),
       (66.31,38.06,35.23),(65.78,37.88,35.05),(64.52,37.11,34.3),(62.77,36.57,33.98),
       (58.75,36.30,33.81),(55.73,36.05,33.59),(52.41,35.92,33.43),
       (50.72,35.60,32.92),(49.94,34.79,32.11),(49.67,33.31,30.98),(49.65,31.24,28.94))
    return part(P,n=166)
def heel():
    P=((.88,49.6,47.62,.026),(1.12,54.11,50.99,.024),(2.33,56.67,53.81,.021),(4.0,56.91,53.96,.023),
       (4.77,54.94,52.77,.024),(5.11,51.49,50.52,.020))
    return part(P,n=147)
def floor_felt(x,y):
    P=((0.,9.31,9.63),(.12,10.59,10.71),(.42,11.82,11.74),
       (1.13,12.08,12.0),(2.13,11.42,11.58),(2.31,9.64,9.83))
    return part(P,(x,y,0.),101,.665)
def liner():
    P=((51.3,35.25,32.56),(54.21,35.52,32.91),(58.35,35.89,33.26),(62.29,36.18,33.47),
       (64.28,36.51,33.62),(64.71,36.99,34.29),(64.37,37.11,34.39),(62.02,36.8,33.96),
       (57.31,36.47,33.75),(53.18,36.13,33.40),(50.91,35.78,33.09))
    return part(P,n=146,loop=True)
def cushion(top):
    if top:
        P=((94.92,32.23,29.38),(95.15,34.7,31.81),(95.61,36.61,33.97),(96.29,36.7,34.18),
           (96.70,35.67,33.07),(96.88,32.14,30.1))
    else:
        P=((49.56,29.9,27.64),(49.65,31.99,29.79),(50.27,33.54,31.55),(51.06,33.73,31.78),
           (51.48,32.40,30.35),(51.57,29.96,27.70))
    return part(P,n=151)
def upper():
    P=((51.78,33.95,31.23),(52.11,34.67,31.85),(53.29,34.73,31.94),(55.89,34.78,32.07),
       (59.44,34.81,32.16),(61.98,34.99,32.18),(64.34,35.39,32.47),(65.16,38.62,35.6),
       (66.81,44.11,41.48,.013),(67.87,47.94,45.43,.018),(69.88,48.93,46.21,.024),(74.84,48.84,46.13,.023),
       (82.17,47.81,45.24,.019),(92.57,46.78,44.41,.017),(103.61,46.21,44.1,.015),(109.41,46.27,44.31,.013),
       (111.28,45.86,43.9,.012),(112.60,44.72,42.61,.01),(113.57,41.8,39.51,.005),
       (113.68,38.81,36.48),(113.11,38.28,35.99),(111.81,37.96,35.49),(108.8,37.68,35.31),
       (104.19,37.59,35.18),(99.48,37.46,35.11),(97.2,37.03,34.56),(95.57,36.45,33.8),
       (94.93,35.34,32.63),(94.9,33.16,30.89))
    return part(P,n=167)
def collar():
    P=((65.52,39.04,36.41),(66.24,39.38,36.61),(67.71,40.88,38.05),
      (68.14,45.91,43.42),(67.9,47.44,45.1),(67.3,47.87,45.53),(66.43,46.57,44.27),
      (65.73,43.84,41.23),(65.38,41.08,38.58))
    return part(P,n=136,loop=True)
def upper_trim():
    P=((110.26,37.87,35.47),(111.9,38.05,35.58),(113.21,38.64,36.29),(114.51,39.26,37.13),
       (114.71,40.44,38.08),(114.45,41.22,38.81),(113.73,41.48,39.01),(112.65,40.21,37.72),
       (111.27,38.89,36.55),(110.12,38.44,36.14))
    return part(P,n=139,loop=True)
def edge_label():
    T=np.linspace(-1.,1.,91);V=[]
    for q in T:
        x=10.86*q;y=-53.43+1.03*q*q;z=21.87+.364*np.cos(q*1.4)
        V.append((x,y,z,.26,.39))
    return tube(V,main=(0.,1.,0.),path_n=None,n=18)
def lower_seam():
    P=((8.18,56.68,54.33),(8.52,57.13,54.62),(9.63,57.62,55.17),
       (11.41,57.90,55.47),(12.24,57.66,55.19),(11.64,57.23,54.78),(9.27,56.97,54.50))
    return part(P,n=139,loop=True)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Base_maple_plinth_with_real_blind_receiver","ash",lower_well())
    A("Base_full_width_soft_protective_heel","soft",heel())
    for i,(x,y) in enumerate(((-32.43,-30.62),(32.43,-30.62),(-32.43,30.62),(32.43,30.62))):
        A(f"Base_separate_low_grip_foot_{i+1}","soft",floor_felt(x,y))
    A("Base_interior_real_rounded_well_side_liner","dark",liner())
    A("Base_independent_cork_seating_insert","cork",cushion(False))
    A("Base_small_tactile_nonbranded_mark","bronze",edge_label())
    A("Base_faint_reveal_edge_band","bronze",lower_seam())
    A("Raise_stack_module_integral_inner_key_and_open_blind_top","clay",upper())
    A("Raise_positive_landing_rounded_shoulder_welt","bronze",collar())
    A("Raise_upper_tapered_reveal_bezel","bronze",upper_trim())
    A("Raise_independent_cork_seating_insert","cork",cushion(True))
    return D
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
    if k=="indicator":
        p.inputs["Emission Color"].default_value=(*c,1.);p.inputs["Emission Strength"].default_value=.38
        return m
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="stone":
        grid=rng.standard_normal((768,768)); micro+=.061*np.sin(TAU*(U*9+V*4))+.058*np.cos(TAU*(U*11.-V*13.))
        micro+=.047*grid-.26*np.maximum(0.,grid-2.11)
    elif k in ("cedar","wood"):
        dx=U-.573;dy=V-.294;R=np.sqrt((dx*1.43)**2+(dy*.51)**2)
        W=U+.027*np.sin(TAU*(.86*V+U*.87))+.014*np.sin(TAU*(2.2*V+U*1.3))
        W+=.027*np.exp(-R*15.)*np.sin(TAU*(U*24.+V*.72))
        ph=TAU*(W*37.+.34*np.sin(TAU*V*1.06))
        ring=np.cos(ph);early=np.maximum(0.,np.cos(ph+.36))**5.
        micro+=.148*ring-.142*early+.077*np.cos(ph*2.14)+.044*np.cos(TAU*(U*91.+V*5.1))
        micro+=.211*np.cos(R*96.+.35*np.sin(U*59.))*np.exp(-R*14.5)-.327*np.exp(-R*22.)
        micro+=.101*np.sin(TAU*(1.35*U+.14*V))
    elif k=="linen":
        micro+=.131*np.cos(TAU*(U*4.-V*12.85))+.078*np.cos(TAU*(U*36.+V*106.))
    elif k in ("brass","bronze"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .73;p.inputs["Coat Weight"].default_value=.092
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
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.173 if k in ("base","leaf","tpe","shirt","cedar","linen","wood") else .096
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Summer Umber / original edge and oak directional UV")
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    u.data.foreach_set("uv",np.ascontiguousarray(coordinates[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    return o
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s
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
    # Keep each requested plane inside the same cross-section neighborhood,
    # but never ask a non-coplanar segment routine to resolve a vertex ring.
    # 0.004137 mm is smaller than the modeled clearances by over 15 times.
    c=T[:,:,axis]
    if np.any(abs(c-h)<2.e-6):h+=.004137
    T=T[(c.min(axis=1)<h)&(c.max(axis=1)>h)]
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








def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Nested base and extension, two actual digital blind sockets in one kit."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Raise_"):o["alternate_digital_stack_layer"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=True,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def section(Q,h,axis=2):return cut(Q[1],float(h),axis)
def auth(g):
    a,b=g[:2];return a,triangles(a,b)
def foot_prop(s,z):
    P=((-0.03,22.4,20.27),(0.08,24.03,21.94),(1.73,25.07,22.61),(5.63,25.79,23.61),
       (18.62,26.1,24.14),(43.81,27.27,24.68),(81.89,28.84,25.78),(110.21,30.17,26.89),
       (115.65,29.04,25.91))
    if s:
        Q=[(u,rr*.83,rr*.796) for u,rr,rf in P];return part(Q,(0.,0.,z),138,.77)
    return part(P,(0.,0.,z),139,.456)
def wells(Q):
    L=Q["Base_maple_plinth_with_real_blind_receiver"];U=Q["Raise_stack_module_integral_inner_key_and_open_blind_top"]
    I=Q["Base_independent_cork_seating_insert"];J=Q["Raise_independent_cork_seating_insert"]
    lower=[];top=[];cork=[];cavity=[]
    for y in np.linspace(-19.58,20.41,45):
        B=section(L,y,1);E=section(U,y,1);AI=section(I,y,1);AJ=section(J,y,1)
        for x in np.linspace(-22.43,23.19,43):
            b=line(B,x);e=line(E,x);q=line(AI,x);p=line(AJ,x)
            assert len(b)==len(e)==len(q)==len(p)==2,(y,x,b,e,q,p)
            assert b[0]<3.2 and 49.57<b[-1]<49.73 and 94.84<e[-1]<94.97,(y,x,b,e)
            assert 51.74<e[0]<51.82 and b[-1]>q[0] and e[-1]>p[0]-.08,(y,x,b,e,q,p)
            lower.append(float(b[1]-b[0]));top.append(float(e[1]-e[0]))
            cork.append(float(p[-1]-q[-1]))
            cavity.append((float(b[-1]-q[0]),float(e[-1]-p[0])))
    return lower,top,cork,cavity
def key(Q):
    W=Q["Base_interior_real_rounded_well_side_liner"]
    U=Q["Raise_stack_module_integral_inner_key_and_open_blind_top"]
    H=Q["Raise_positive_landing_rounded_shoulder_welt"]
    L=Q["Base_maple_plinth_with_real_blind_receiver"]
    margins=[];movement=[];seats=[]
    for h in np.linspace(52.24,64.03,37):
        A=section(W,h);B=section(U,h)
        margins.extend(gaps(A,B,np.zeros(2),81,.639,1.935,"actual independent key in lined well",h,True))
    for pos in np.linspace(0.,15.4,17):
        lo=max(52.31,52.31+pos)
        if lo>64.05:continue
        for z in np.linspace(lo,64.05,8):
            A=section(W,z);B=section(U,z-pos)
            movement.extend(gaps(A,B,np.zeros(2),31,.605,2.21,"sliding keyed rim section", (pos,z),True))
    for y in np.linspace(-16.71,16.81,39):
        A=section(H,y,1);B=section(U,y,1);C=section(L,y,1)
        for x in np.r_[np.linspace(-45.91,-42.89,11),np.linspace(42.87,45.37,11)]:
            R=line(A,x);T=line(B,x);p=line(C,x)
            assert len(R)==len(T)==len(p)==2,(y,x,R,T,p)
            d=float(R[0]-p[-1]);e=float(R[-1]-T[0])
            assert -1.25<d<.47 and e>-.29,(y,x,d,e)
            seats.append((d,e))
    return margins,movement,seats
def two_feet(Q):
    L=Q["Base_interior_real_rounded_well_side_liner"];U=Q["Raise_stack_module_integral_inner_key_and_open_blind_top"]
    f=[]
    for level,n in ((LOW_Z,L),(HIGH_Z,U)):
        temp=[]
        for k in (0,1):
            A=auth(foot_prop(k,level))
            for z in np.linspace(level+1.816,level+12.35,20):
                B=section(A,z);P=section(n,z)
                temp.extend(gaps(P,B,np.zeros(2),57,8.4,27.5,"pure virtual bedfoot forms with visible gap",(level,k,float(z)),True))
        f.extend(temp)
    return f
def floor(Q):
    heel=Q["Base_full_width_soft_protective_heel"]
    out=[]
    for j,(x,y) in enumerate(((-32.43,-30.62),(32.43,-30.62),(-32.43,30.62),(32.43,30.62))):
        R=Q[f"Base_separate_low_grip_foot_{j+1}"][0];B=section(heel,y+.083,1);U=line(B,x+.033)
        assert len(U)==2 and float(R[:,2].min())<.001 and float(R[:,2].max()-U[0])>1.34
        out.append(float(R[:,2].max()-U[0]))
    return out
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==14,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
                                     volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    a,b,c,positions=wells(Q);d,e,f=key(Q);g=two_feet(Q);foot=floor(Q)
    V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,blind_cups_and_independent_raise_insert_proof=dict(
       world_size_mm=np.ptp(V,axis=0).tolist(),actual_blind_floor_columns=len(a)+len(b),
       real_lower_blind_solid_floor_mm=[min(a),max(a)],real_upper_blind_solid_floor_mm=[min(b),max(b)],
       measured_seat_height_change_mm=[min(c),max(c)],keyed_radial_cross_surface_test_count=len(d),
       actual_radial_key_to_well_gap_mm=[min(d),max(d)],
       genuine_digitally_sliding_key_witness_count=len(e),positive_outer_shoulder_cross_section_count=len(f),
       two_illustrative_bedfoot_shape_cases_probes=len(g),actual_digital_bedfoot_non_contact_gap_range_mm=[min(g),max(g)],
       four_independent_grip_feet_section_overlap_mm=foot,
       scope="Digital geometry only, no safe furniture height, assembly, loads, fit, or material recommendation."),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print(ASSET,"AUDIT PASS",mode,raw,flush=True)
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def framed(c,parts,aspect):
    x=np.concatenate([np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in parts])
    quat=c.rotation_euler.to_quaternion()
    R=np.array(tuple(quat@Vector((1.,0.,0.))));U=np.array(tuple(quat@Vector((0.,1.,0.))))
    P=x@np.column_stack((R,U));lo=P.min(axis=0);hi=P.max(axis=0);mid=.5*(lo+hi)
    p=np.array(tuple(c.location));p+=R*(mid[0]-p@R)+U*(mid[1]-p@U)
    c.location=Vector(tuple(p));W=hi-lo
    c.data.ortho_scale=max(float(W[0])/((.802)*min(1.,1./aspect)),float(W[1])/((.802)*min(1.,aspect)))















def stage_bed(actors):
    wood=woven("Stage only / warm brown underframe demonstration",(.209,.116,.068),.612,.0,"wood")
    dummy=woven("Stage only / quiet gray sample-support context",(.168,.149,.117),.712,.0,"rubber")
    linen=woven("Stage only / lightly padded moss bed corner context",(.238,.230,.168),.857,.27,"linen")
    for x,y in ((0.,0.),(-552.3,0.),(0.,556.6),(-552.3,556.6)):
        p,f,u=foot_prop(0,HIGH_Z)
        actors.append(obj("Stage only / unsupported bedfoot geometry witness", (p+np.asarray((x,y,0.)),f,u),[wood]))
        if abs(x+y)>0:
            p=oval((x,y,49.2),(51.,51.,49.0),.35,n=103)
            actors.append(obj("Stage only / neutral bedfoot context placeholder",p,[dummy]))
    F=oval((-276.45,278.3,206.74),(316.3,330.23,14.28),.29,n=140)
    actors.append(obj("Stage only / small cutaway section of bed frame",F,[wood]))
    F=oval((-274.25,279.27,246.77),(312.29,327.84,25.54),.26,n=139)
    actors.append(obj("Stage only / moss mattress corner context",F,[linen]))
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view=="low":
        for o in parts:
            if o.name.startswith("Raise_"):o.hide_render=True
    if view=="exploded":
        for o in parts:
            if o.name.startswith("Raise_"):o.location.z=.052
    if view=="use":stage_bed(props)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=9.,location=(0.,0.,-.00016))
    stage_m=bpy.data.materials.new("Stage only / chestnut shadow woven stage")
    stage_m.diffuse_color=(.035,.024,.025,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.034,.022,.024,1.);p.inputs["Roughness"].default_value=.859
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=748.;b.inputs["Strength"].default_value=.151;b.inputs["Distance"].default_value=.000106
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Warm side raking light for the oak and high rim",(.189,-.329,.421),38.7,.242,.315,(1.,.935,.863)),
        ("Edge contrast behind the high clay rim",(-.254,.284,.479),40.2,.253,.366,(1.,.859,.735)),
        ("Soft cool reflected shadow",(.361,.247,.284),12.6,.248,.286,(.89,.937,1.)),
        ("Low glint only for the heel joint",(.238,-.283,.116),4.9,.142,.172,(1.,.887,.812)),
    )
    target=(0.,0.,.066)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / muted warm cocoa-canvas background");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.448,.378,.373,1.);p.inputs["Strength"].default_value=.099
    d=bpy.data.cameras.new("Summer Umber / true recessed two-height bed-foot riser");d.type="ORTHO";d.clip_start=.001;d.clip_end=10.
    o=bpy.data.objects.new("Summer Umber / true recessed two-height bed-foot riser",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.332,-.356,.283);aim(o,(0.,.0,.057));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.461,-.617,.348);aim(o,(-.007,.033,.137));d.ortho_scale=.441
    elif view=="low":
        o.location=(.274,-.245,.265);aim(o,(.0,.0,.039));framed(o,[z for z in parts if z.name.startswith("Base_")],aspect)
    elif view=="exploded":
        o.location=(.335,-.394,.299);aim(o,(0.,.0,.082));framed(o,parts,aspect)
    elif view=="foot":
        o.location=(.225,-.298,.048);aim(o,(0.,.0,.026));d.ortho_scale=.209
    else:
        o.location=(.268,-.221,.390);aim(o,(0.,0.,.089));d.ortho_scale=.205
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.55
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","well","use","low","exploded","foot"),nargs="?")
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
