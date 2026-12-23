"""H272 Morning Birch: original folding-leg breakfast bed tray.
Function references, not product copies:
https://www.ikea.com/jp/ja/p/klipsk-bed-tray-grey-50330550/
https://www.winsomewood.com/products/94725
Gentle oat oak deck, recessed woven inlay, two true hand apertures and two
independent leg-pair pivots in editable BLEND and GLB. Breakfast/bed actors
are photo-only. Digital geometry validation is not physical load testing.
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

ASSET="H272";STEM="h272_morning_birch_folding_bed_tray";M=.001;TAU=math.tau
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
MATS={
 "oak":("Morning Birch / smoothed honeyed oak and molded ash edge",(.354,.230,.129),.546,.0,"wood"),
 "end":("Morning Birch / oil-warmed endgrain finger frame",(.281,.167,.092),.584,.0,"alder"),
 "leg":("Morning Birch / cinnamon bending veneer legs",(.261,.160,.087),.584,.0,"wood"),
 "pad":("Morning Birch / deep cocoa felt protection",(.107,.078,.053),.852,.16,"rubber"),
 "metal":("Morning Birch / matte walnut-bronze folding pivots",(.252,.171,.108),.528,.0,"bronze"),
 "brass":("Morning Birch / muted glazed bronze hand rim",(.315,.203,.119),.47,.0,"brass"),
 "tex":("Morning Birch / woven ginger-oat removable surface insert",(.338,.232,.153),.828,.28,"linen"),
}
def dat(v,f):
    v,f=data(v,f);return v,f,stack((v[:,0]+.354*v[:,1])/122.5,(v[:,2]+.09*v[:,1])/64.)
def deck():
    P=((221.12,259.,155.92),(221.34,269.23,162.3),(222.98,274.46,165.68),(225.83,277.21,166.68),
       (233.64,277.24,166.69),(235.89,275.91,165.31),(237.23,273.63,163.69),
       (237.45,267.,158.02),(237.48,252.41,146.51))
    return disc(P,n=176,e=.263)
def mat():
    P=((237.34,252.2,147.68),(237.39,256.51,151.10),(238.02,259.27,153.04),
       (238.77,260.46,153.83),(239.26,260.89,153.91),(239.84,259.34,152.99),
       (240.21,256.79,151.04),(240.24,248.,145.8))
    return disc(P,n=164,e=.287)
def main_edge(s):
    C=(0.,s*164.0,242.3);P=((-269.1,3.91,5.91),(-267.5,6.42,8.31),(-260.9,7.42,9.37),
        (-248.4,7.66,10.03),(-162.77,7.32,10.17),(0.,7.35,10.2),(164.43,7.47,10.11),
        (250.01,7.68,10.20),(262.82,7.55,9.89),(268.83,6.51,8.47),(270.07,5.23,7.08))
    return disc(P,C,112,0,False,.42)
HANDLE_Z=250.7
def end(s):
    N=198;ph=np.arange(N)*TAU/N
    E=stack(np.cos(ph),np.sin(ph));C=np.asarray((0.,HANDLE_Z));G=np.asarray((0.,245.5))
    lo=np.zeros(N);hi=np.full(N,230.)
    for _ in range(44):
        t=.5*(lo+hi);P=C+t[:,None]*E-G
        ok=(abs(P[:,0]/174.8)**5.8+abs(P[:,1]/29.3)**4.2)<1.
        lo=np.where(ok,t,lo);hi=np.where(ok,hi,t)
    O=C+lo[:,None]*E;V=[]
    def inner(a,b):
        return C+E*(abs(E[:,0]/a)**2.78+abs(E[:,1]/b)**2.78)[:,None]**(-1./2.78)
    def add(x,P):V.extend(stack(s*(x+0.*P[:,0]),P[:,0],P[:,1]))
    for x,a,b in ((266.4,58.61,8.65),(268.23,57.39,7.84),(269.5,56.81,7.34),
       (271.6,56.31,7.02),(279.3,56.34,7.04),(281.35,57.07,7.38),(283.54,58.42,8.25),(284.07,59.89,9.26)):
        add(x,inner(a,b))
    A=inner(59.89,9.26)
    for q in np.unique(np.r_[np.linspace(.016,.935,43),.971,1.]):
        add(284.15-2.35*S((q-.942)/.058),(1.-q)*A+q*O)
    for x,f in ((280.61,.994),(276.19,.995),(271.17,.995),(267.61,.985),(266.1,.977)):
        add(x,G+(O-G)*f)
    B=inner(60.72,9.54)
    for q in np.r_[np.linspace(.977,.0,34)]:
        add(264.7+1.4*S((q-.921)/.077),(1.-q)*B+q*(G+(O-G)*.977))
    A=inner(59.7,9.11);add(265.12,A)
    F=[]
    for j in range(len(V)//N):F+=rows(j*N,((j+1)%(len(V)//N))*N,N)
    return dat(V,F)
def end_inlay(s):
    P=((281.61,57.14,7.51),(282.24,57.64,7.78),(283.88,58.94,8.68),
       (284.51,60.26,9.31),(284.27,60.9,9.56),(283.74,60.53,8.97),(282.72,59.02,8.39),
       (281.43,58.13,7.86))
    return disc([(s*x,y,z) for x,y,z in P],(0.,0.,HANDLE_Z),124,0,True,.727)
def rootleg(s):
    C=((0.,-HY,0.,6.4,7.1),(.02,-HY,-5.91,7.2,7.6),(.351,-HY,-13.54,7.56,7.91),
       (1.68,-117.8,-37.5,8.0,8.7),(4.17,-119.8,-74.6,8.35,9.0),(8.12,-122.8,-115.41,8.12,8.88),
       (12.0,-124.9,-153.59,7.93,8.50),(16.51,-124.3,-180.73,7.61,8.12),
       (20.12,-120.5,-189.93,7.44,7.68),(22.44,-112.2,-195.2,7.47,7.68),
       (23.81,-96.7,-197.51,7.18,7.62),(24.17,-57.1,-197.78,7.02,7.45),(24.40,0.,-197.84,6.96,7.40),
       (24.17,57.1,-197.78,7.02,7.45),(23.81,96.7,-197.51,7.18,7.62),(22.44,112.2,-195.2,7.47,7.68),
       (20.12,120.5,-189.93,7.44,7.68),(16.51,124.3,-180.73,7.61,8.12),(12.0,124.9,-153.59,7.93,8.50),
       (8.12,122.8,-115.41,8.12,8.88),(4.17,119.8,-74.6,8.35,9.0),(1.68,117.8,-37.5,8.,8.7),
       (.351,HY,-13.54,7.56,7.91),(.02,HY,-5.91,7.2,7.6),(0.,HY,0.,6.4,7.1))
    return tube([(s*(x+PX),y,z+PZ,a,b) for x,y,z,a,b in C],main=(1.,0.,0.),path_n=184,n=64)
def foot(s,a):
    x=s*(PX+24.35);y=a*91.0
    P=((0.,6.9,19.7),(.11,7.68,22.5),(.69,8.5,24.1),(2.62,8.91,24.3),
       (4.3,8.47,23.7),(5.22,7.30,22.2),(5.93,5.82,20.1))
    return disc(P,(x,y,0.),98,2,False,.39)
def support(s,j):
    g=(s*PX,j*HY,0.)
    P=((217.67,17.23,17.91),(218.21,19.71,19.22),(219.97,20.36,19.94),
       (222.99,19.89,19.61),(225.11,18.55,18.93),(225.51,15.72,16.14))
    return disc(P,g,91,2,False,.36)
def ear(s,j,m):
    x=s*PX;y=j*HY+m*9.9
    P=((-2.72,4.80),(-2.58,4.70),(2.58,4.70),(2.72,4.80),(3.01,5.45),
      (2.78,8.25),(2.34,9.64),(0.,10.08),(-2.34,9.64),(-2.78,8.25),(-3.01,5.45))
    return disc(P,(x,y,PZ),96,1,True)
def ring(s,j):
    P=((-5.57,4.79),(-5.43,4.69),(0.,4.69),(5.43,4.69),(5.57,4.79),(5.83,5.82),
       (5.63,8.25),(5.14,9.06),(3.9,9.31),(-3.9,9.31),(-5.14,9.06),(-5.63,8.25),(-5.83,5.82))
    return disc(P,(s*PX,j*HY,PZ),102,1,True)
def axle(s,j):
    P=((-15.17,4.99),(-14.94,6.43),(-13.57,6.41),(-13.04,5.13),(-12.89,4.33),
      (12.89,4.33),(13.04,5.13),(13.57,6.41),(14.94,6.43),(15.17,4.99))
    return disc(P,(s*PX,j*HY,PZ),112,1,False)
def stop(s,j):
    # Quiet opening stop next to the real hinge, starting just above its shoulder.
    c=(s*(PX+16.9),j*(HY+.7),215.5)
    return oval(c,(5.8,5.3,4.9),.35,2,86)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Deck_continuous_rim_supported_oak_floor","oak",deck());A("Removable_ginger_oat_woven_inlay","tex",mat())
    for a,k in ((-1,"L"),(1,"R")):
        A(f"Fixed_long_turned_lip_{k}","oak",main_edge(a))
        A(f"Fixed_true_through_hand_frame_{k}","end",end(a))
        A(f"Fixed_tawny_inner_finger_bezel_{k}","brass",end_inlay(a))
        A(f"Move_{k}_continuous_curved_leg_frame","leg",rootleg(a))
        for b,q in ((-1,"F"),(1,"B")):
            A(f"Move_{k}_true_floor_felt_{q}","pad",foot(a,b))
            A(f"Move_{k}_rotor_through_bushing_{q}","metal",ring(a,b))
            A(f"Fixed_{k}_subdeck_hinge_shoulder_{q}","end",support(a,b))
            A(f"Fixed_{k}_seat_axle_{q}","brass",axle(a,b))
            A(f"Fixed_{k}_open_ear_{q}_negative","metal",ear(a,b,-1))
            A(f"Fixed_{k}_open_ear_{q}_positive","metal",ear(a,b,1))
            A(f"Fixed_{k}_soft_reveal_stop_{q}","pad",stop(a,b))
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
    u=a.uv_layers.new(name="Morning Birch / original grain and textile UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Two independent editable Y-axis pivots in neutral standing pose."
    mats={k:woven(*p) for k,p in MATS.items()}
    joints={}
    for k,x in (("L",-PX),("R",PX)):
        node=bpy.data.objects.new(f"Fold_root_{k}",None);node.empty_display_type="PLAIN_AXES"
        node.empty_display_size=.019;node.location=(x*M,0.,PZ*M)
        node["fold_rotation_about_y_degrees"]=(-92. if k=="L" else 92.)
        s.collection.objects.link(node);joints[k]=node
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Move_"):
            joint=joints[name[5]];o.parent=joint
            o.location=tuple(-float(x) for x in joint.location)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=False,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def sec(Q,h,axis):
    return cut(Q[1],float(h),axis)
def handle_hole(Q,k):
    pos=(1. if k=="R" else -1.)
    f=Q[f"Fixed_true_through_hand_frame_{k}"];b=Q[f"Fixed_tawny_inner_finger_bezel_{k}"]
    rays=[];width=[];window=[]
    for x in pos*np.linspace(267.331,283.217,31):
        P=sec(f,x,0)
        assert len(P)>130
        for v in (np.arange(63,dtype=float)+.221)*TAU/63.:
            q=np.asarray((math.cos(v),math.sin(v)));r=radial(P,np.asarray((0.,HANDLE_Z)),q)
            assert r is not None and 6.91<r<60.24,(k,x,v,r)
            rays.append(r)
        X=line(P[:,:,::-1],HANDLE_Z+.071);Z=line(P,.814)
        assert len(X)==len(Z)==4,(x,X,Z)
        assert X[2]-X[1]>111.0 and Z[2]-Z[1]>13.96,(x,X,Z)
        width.append((X[2]-X[1],Z[2]-Z[1]))
        B=sec(b,x,0)
        if len(B):
            Xr=line(B[:,:,::-1],HANDLE_Z+.112)
            assert len(Xr)==4 and Xr[2]-Xr[1]>113.,(k,x,Xr)
        for y in np.linspace(-48.31,48.271,39):
            p=line(P,y)
            assert len(p)==4 and p[1]<HANDLE_Z-3.8 and p[2]>HANDLE_Z+3.82,(k,x,y,p)
            window.append(float(p[2]-p[1]))
    return np.asarray(width),rays,window
def hinge(Q,k):
    c1=(1. if k=="R" else -1.)*PX;c=np.asarray((c1,PZ))
    radial_checks=[];link_gaps=[];mount=[]
    for d,Y in (("F",-HY),("B",HY)):
        pin=Q[f"Fixed_{k}_seat_axle_{d}"];moving=Q[f"Move_{k}_rotor_through_bushing_{d}"]
        ear0=Q[f"Fixed_{k}_open_ear_{d}_negative"];ear1=Q[f"Fixed_{k}_open_ear_{d}_positive"]
        P=Q[f"Fixed_{k}_subdeck_hinge_shoulder_{d}"];buffers=Q[f"Fixed_{k}_soft_reveal_stop_{d}"]
        for a in np.linspace(-4.78,4.81,17):
            A=sec(moving,Y+a,1);B=sec(pin,Y+a,1)
            radial_checks.extend(gaps(A,B,c,71,.316,.400,"moving bushing wraps intended through axle",(k,d,a),True))
        for a,phase in ((ear0,-9.9),(ear1,9.9)):
            for h in np.linspace(Y+phase-2.19,Y+phase+2.27,11):
                A=sec(a,h,1);B=sec(pin,h,1)
                radial_checks.extend(gaps(A,B,c,57,.319,.456,"visible clevis ears on same pin",(k,d,h),True))
        t0=float(moving[0][:,1].min()-ear0[0][:,1].max());t1=float(ear1[0][:,1].min()-moving[0][:,1].max())
        assert min(t0,t1)>.94,(k,d,t0,t1)
        assert float(P[0][:,2].min()-moving[0][:,2].max())>.112
        g=Q["Deck_continuous_rim_supported_oak_floor"];u=sec(g,Y+.031,1)
        zz=line(u,c1+.281)
        assert len(zz)==2 and P[0][:,2].min()<zz[0]<P[0][:,2].max()
        assert buffers[0][:,2].max()<P[0][:,2].max() and buffers[0][:,2].min()<P[0][:,2].min()
        mount.append(float(P[0][:,2].max()-zz[0]));link_gaps.extend((t0,t1))
    return radial_checks,link_gaps,mount
def pose(v,side,t):
    center=np.array((side*PX,0.,PZ));x=v-center;a=side*t
    C=math.cos(a);S0=math.sin(a)
    return stack(x[:,0]*C+x[:,2]*S0,x[:,1],-x[:,0]*S0+x[:,2]*C)+center
def motion(Q):
    B=[[v for n,(v,t) in Q.items() if n.startswith(f"Move_{k}_")] for k in ("L","R")]
    assert len(B[0])==len(B[1])==5
    A=[np.concatenate(g) for g in B];side_gaps=[];deck_gaps=[]
    H=float(Q["Deck_continuous_rim_supported_oak_floor"][0][:,2].min())
    # Sample independent joint positions and compare all vertex-aligned
    # envelope extrema. This tests a continuous hinge model, not a size swap.
    steps=np.linspace(0.,FOLD,57)
    pre=[[pose(g,s,t) for t in steps] for g,s in zip(A,(-1,1))]
    for t,R,L in zip(steps,pre[1],pre[0]):
        side_gaps.append(float(R[:,0].min()-L[:,0].max()))
        deck_gaps.append(float(H-max(R[:,2].max(),L[:,2].max())))
    # The closest X extrema are independent; verify arbitrary left/right
    # linkage positions, not just simultaneous identical rotations.
    dL=max(float(L[:,0].max()) for L in pre[0]);dR=min(float(R[:,0].min()) for R in pre[1])
    assert min(side_gaps)>31.6 and dR-dL>31.6 and min(deck_gaps)>2.55,(min(side_gaps),dR-dL,min(deck_gaps))
    resting=np.concatenate([v for n,(v,t) in Q.items() if not n.startswith("Move_")])
    folded=np.concatenate([resting,pre[0][-1],pre[1][-1]])
    O=np.concatenate([v for v,t in Q.values()]);knee=[]
    for z in np.linspace(63.23,177.71,51):
        R=sec(Q["Move_R_continuous_curved_leg_frame"],z,2)
        L=sec(Q["Move_L_continuous_curved_leg_frame"],z,2)
        sep=float(R[:,:,0].min()-L[:,:,0].max())
        assert sep>454.8,(z,sep)
        knee.append(sep)
    for k in ("L","R"):
        for side in ("F","B"):
            v=Q[f"Move_{k}_true_floor_felt_{side}"][0]
            assert 0.<=float(v[:,2].min())<.001
    h=float(np.ptp(folded[:,2]))
    assert 81.8<h<98.4 and float(np.ptp(O[:,2]))>271.,(h,float(np.ptp(O[:,2])))
    return dict(open_size_mm=np.ptp(O,axis=0).tolist(),folded_size_mm=np.ptp(folded,axis=0).tolist(),
       actual_pivot_degrees=math.degrees(FOLD),rotational_sweep_sections=len(steps),actual_hip_space_sections=len(knee),
       actual_open_internal_unobstructed_width_mm=[min(knee),max(knee)],lowest_pairwise_frame_clearance_mm=dR-dL,
       lowest_gap_to_tray_deck_during_motion_mm=min(deck_gaps))
def orient(roots,angle):
    for k,sg in (("L",-1.),("R",1.)):
        r=roots[f"Fold_root_{k}"];r.rotation_mode="XYZ";r.rotation_euler.y=sg*angle
def native_pose(roots,mesh):
    # Also verify the imported Blender frame itself: an Euler rotation on
    # an object left in QUATERNION mode would not actually fold anything.
    if not all(hasattr(r.matrix_world,"to_3x3") for r in roots.values()):return None
    M=[np.asarray(r.matrix_world.to_3x3()) for r in roots.values()]
    assert max(float(np.abs(m-np.eye(3)).max()) for m in M)<.00025
    C=[]
    for o in mesh:
        if not o.name.startswith("Move_"):continue
        way=-1 if o.name[5]=="L" else 1
        sample=list(o.data.vertices)[::max(1,len(o.data.vertices)//43)]
        S=np.asarray([tuple(o.matrix_world@v.co) for v in sample])*1000.
        C.append((o,way,sample,S))
    out=[]
    try:
        for t in (FOLD*.245,FOLD*.776,FOLD):
            orient(roots,t);bpy.context.view_layer.update()
            for o,way,sample,S in C:
                w=np.asarray([tuple(o.matrix_world@v.co) for v in sample])*1000.
                err=np.linalg.norm(w-pose(S,way,t),axis=1)
                out.extend(err.tolist())
        assert len(out)>1240 and max(out)<.084,(len(out),max(out))
    finally:
        orient(roots,0.);bpy.context.view_layer.update()
    return dict(native_transformed_sample_count=len(out),maximum_coordinate_error_mm=max(out))
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==38,(len(mesh),len(D))
    roots={o.name.split(".")[0]:o for o in s.objects if o.type=="EMPTY" and o.name.startswith("Fold_root_")}
    assert set(roots)=={"Fold_root_L","Fold_root_R"},set(roots)
    for k,j in (("L",-1),("R",1)):
        R=roots[f"Fold_root_{k}"];Z=np.asarray(tuple(R.matrix_world.translation))*1000.
        assert np.linalg.norm(Z-np.asarray((j*PX,0.,PZ)))<.003,(k,Z)
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if n.startswith("Move_"):assert o.parent==roots[f"Fold_root_{n[5]}"],(n,o.parent)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
                               volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D)
    holes=[];fits=[]
    for k in ("L","R"):holes.append(handle_hole(Q,k));fits.append(hinge(Q,k))
    result=dict(asset=ASSET,format=mode,objects=A,folding_joint_and_helpful_tray=dict(
       hinge_open_and_folded_geometry=motion(Q),
       native_parent_rotation_witness=native_pose(roots,mesh),
       two_genuine_handle_radial_probes=sum(len(v[1]) for v in holes),
       two_genuine_handle_clear_path_probes=sum(len(v[2]) for v in holes),
       smallest_handle_cross_section_dimensions_mm=np.vstack([x[0] for x in holes]).min(axis=0).tolist(),
       two_moving_pivot_frames_actual_radial_probes=sum(len(v[0]) for v in fits),
       real_pivot_radial_space_mm=[min(min(v[0]) for v in fits),max(max(v[0]) for v in fits)],
       axial_gap_each_bushing_adjacent_ear_mm=[min(min(v[1]) for v in fits),max(max(v[1]) for v in fits)],
       scope="Digital geometric witness only; no comfort or load claims."),blender=bpy.app.version_string)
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









def staging():
    mats={
      "porcelain":woven("Stage only / walnut-smoke matte breakfast porcelain",(.174,.199,.159),.623,.0,"stone"),
      "clay":woven("Stage only / warm cocoa red ceramic",(.321,.129,.084),.625,.0,"stone"),
      "cloth":woven("Stage only / pale moss bed linen",(.163,.210,.147),.858,.29,"linen"),
      "bed":woven("Stage only / toast-grey cover across the bed",(.228,.175,.130),.866,.26,"linen"),
      "toast":woven("Stage only / orange wheat toasted bread",(.408,.224,.099),.878,.09,"stone")
    }
    A=[]
    def add(n,g,k):A.append(obj("Stage only / "+n,g,[mats[k]]))
    P=((240.15,16.2),(240.48,27.1),(241.57,31.8),(242.46,33.3),(245.3,42.1),
       (247.55,42.5),(247.89,40.1),(246.09,34.),(244.15,28.13),(243.71,14.56),(243.72,3.38))
    add("plate base and visible ceramic lip",disc(P,(-69.91,24.3,0.),111),"porcelain")
    Q=((241.01,21.9),(242.4,23.7),(246.3,24.01),(257.5,27.49),(274.83,29.18),
       (294.97,30.71),(299.2,30.26),(300.3,29.3),(299.43,28.52),(294.34,28.04),(277.1,26.15),
       (256.57,24.7),(245.01,22.3),(244.32,2.95))
    V,F,U=disc(Q,(91.12,-42.27,0.),110)
    add("independent breakfast cup",(V,F,U),"clay")
    G=[]
    for i,t in enumerate(np.arange(111)/111.*TAU):
        G.append((119.76+11.04*np.cos(t),-42.27+0.04*np.sin(t),270.69+17.65*np.sin(t),2.91,3.04))
    add("open ceramic cup handle",tube(G,main=(0.,1.,0.),path_n=None,n=26,loop=True),"clay")
    add("warm breakfast toast",oval((-68.2,24.1,251.2),(27.9,23.9,7.7),.42,n=103),"toast")
    add("folded washed cloth",oval((84.3,77.4,245.9),(52.11,23.8,5.54),.28,n=105),"cloth")
    add("bed base in frame only",oval((0.,12.3,-67.01),(558.,393.,63.4),.232,n=128),"bed")
    add("selected quilt edge bed actor",oval((5.,9.3,-17.82),(552.,387.,15.22),.28,n=131),"cloth")
    return A

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[];ground=-.00017
    if view=="folded":
        roots={o.name.split(".")[0]:o for o in s.objects if o.type=="EMPTY" and o.name.startswith("Fold_root_")}
        orient(roots,FOLD)
    bpy.context.view_layer.update()
    if view=="folded":ground=min(float((o.matrix_world@p.co)[2]) for o in parts for p in o.data.vertices)-.00017
    if view=="use":
        props=staging();ground=-.104
    if view=="hinge":ground=-.041
    bpy.ops.mesh.primitive_plane_add(size=10.,location=(0.,0.,ground))
    stage_m=bpy.data.materials.new("Stage only / dark tobacco and warm berry")
    stage_m.diffuse_color=(.032,.020,.025,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.032,.020,.024,1.);p.inputs["Roughness"].default_value=.861
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=702.;b.inputs["Strength"].default_value=.154;b.inputs["Distance"].default_value=.000117
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Warm raking breakfast window",(.39,-.783,.821),133.,.387,.718,(1.,.934,.856)),
        ("Oak back edge in warmer color",(-.510,.482,.797),111.,.39,.671,(1.,.863,.740)),
        ("Subtle blue indirect fill",(.54,.366,.491),25.,.41,.376,(.893,.941,1.)),
        ("Under-deck warm pivot separation",(.447,-.65,.104),13.9,.28,.24,(1.,.887,.825)),
    )
    target=(0.,-.003,.170)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / warm and subdued toast glint");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.452,.378,.391,1.);p.inputs["Strength"].default_value=.098
    d=bpy.data.cameras.new("Morning Birch / independent hinged breakfast tray");d.type="ORTHO";d.clip_start=.002;d.clip_end=13.
    o=bpy.data.objects.new("Morning Birch / independent hinged breakfast tray",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.822,-.846,.578);aim(o,(0.,0.,.122));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.799,-.979,.803);aim(o,(0.,0.,.119));d.ortho_scale=1.21
    elif view=="folded":
        o.location=(.746,-.708,.394);aim(o,(0.,0.,.219));framed(o,parts,aspect)
    elif view=="handle":
        o.location=(.671,-.381,.368);aim(o,(.271,-.004,.246));d.ortho_scale=.402
    elif view=="underside":
        o.location=(.641,-.767,.153);aim(o,(0.,0.,.203));framed(o,parts,aspect)
    else:
        o.location=(.481,-.414,.141);aim(o,(.227,-.124,.207));d.ortho_scale=.188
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
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","handle","use","hinge","folded","underside"),nargs="?")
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
