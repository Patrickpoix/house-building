"""H279 Soil Oat: original three-sided tailored linen bed skirt.
Functional references, not copies:
https://parachutehome.com/pages/details-linen-bed-skirt
https://www.superiorcustomlinens.com/houndstooth-natural-linen-bed-skirt-tailored-pleats/
Independent under-mattress fabric, tailored drapes, a genuinely open head
edge, overlapping foot returns and stitched hems. Bed frame and mattress are
photo context only. This is not a fit, wrinkle simulation or textile spec.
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

ASSET="H279";STEM="h279_soil_oat_tailored_linen_bed_skirt";M=.001;TAU=math.tau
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

RX=779.2;YH=-1011.8;YF=1014.7;ZTOP=362.7
MATS={
 "deck":("Soil Oat / dense warm oat under-mattress cotton percale",(.292,.232,.164),.866,.18,"shirt"),
 "linen":("Soil Oat / tobacco-sand stonewashed linen fall",(.264,.204,.138),.864,.34,"linen"),
 "header":("Soil Oat / warmly muted seam facing above linen fall",(.217,.160,.102),.847,.26,"shirt"),
 "stitch":("Soil Oat / earthy pale oat yarn double needle hems",(.374,.290,.191),.847,.24,"shirt"),
 "back":("Soil Oat / olive-cocoa concealed grip at open head",(.135,.149,.104),.872,.23,"rubber"),
}
def geom(v,f,uv=None):
    v,f=data(v,f)
    if uv is None:uv=stack((v[:,0]+.47*v[:,1])/214.,v[:,2]/169.)
    return v,f,uv
def pair_pleat(u,c,w,k):
    return k*(.823*np.exp(-((u-c)/w)**6)-.476*np.exp(-((u-c-w*1.36)/(.49*w))**2)
         -.489*np.exp(-((u-c+w*1.31)/(.58*w))**2))
def side(u,h,sg):
    u=np.asarray(u);h=np.asarray(h)
    hh=31.1+3.12*np.sin(TAU*(1.35*u+.08*sg))+2.19*np.cos(TAU*(4.3*u-.08*sg))
    y=YH+(YF-YH+4.2)*u+(2.35*np.sin(TAU*u*2.21)+.48*sg)*h
    p0=pair_pleat(u,.366+.007*sg,.0209,18.6)
    p1=pair_pleat(u,.703+.006*sg,.0193,17.90)
    f=(p0+p1)*(1.-.29*S(h)) + (5.34*np.sin(TAU*(3.11*u+.16*h))+.86*np.cos(TAU*11.22*u))*np.sin(np.pi*h)**.7
    # Side folds peter out before the flared overlap returns at the foot end.
    f*=S((.999-u)/.057)*S(u/.068)
    f+=3.19*h+1.45*np.sin(h*np.pi)*np.sin(u*TAU*1.92)
    x=sg*(RX-1.72+f*S(h/.074))
    z=ZTOP-(ZTOP-hh)*h+.88*np.sin(TAU*(u*7.1-.16*h))*np.sin(h*np.pi)
    return stack(x,y,z)
def foot(u,h):
    u=np.asarray(u);h=np.asarray(h)
    z0=30.51+2.9*np.sin(TAU*(1.3*u+.17))+1.45*np.cos(TAU*4.67*u)
    x=(2.*u-1.)*(RX+12.6)+1.35*np.cos(TAU*u*2.09)*h
    pleat=pair_pleat(u,.294,.026,17.81)+pair_pleat(u,.704,.024,17.10)
    y=YF+6.9+(pleat*(1.-.23*S(h))+5.25*np.sin(TAU*(2.87*u+.18*h))*np.sin(np.pi*h)**.59)*S(h/.086)
    y+=2.46*h
    z=ZTOP-(ZTOP-z0)*h+.67*np.cos(TAU*(u*6.4-.21*h))*np.sin(h*np.pi)
    return stack(x,y,z)
def ret(u,h,sg):
    u=np.asarray(u);h=np.asarray(h)
    # A real independent draped return overlays the last part of each side
    # panel. Its cloth boundary ends outside the primary side beneath the
    # edge, no intersecting twin silhouettes or pretend painted corner.
    y=YF+6.9-u*107.85+2.46*h*(1.-u)
    f=13.25+3.28*S(u*6.1)+3.91*np.sin(np.pi*u)*np.sin(np.pi*h)+.63*sg*np.sin(7.1*h)
    x=sg*(RX+f +(.55+.76*sg)*(1.-u)*h)
    z0=30.91+1.87*np.cos(TAU*(.37*u+.07*sg))
    z=ZTOP-(ZTOP-z0)*h+.8*np.sin(h*np.pi)*u
    return stack(x,y,z)
def panel(fn,n,m,normal,uvscope,thick=1.38,H=(0.,1.)):
    U,V=np.meshgrid(np.linspace(0.,1.,n),np.linspace(H[0],H[1],m))
    inside=fn(U,V).reshape(-1,3)
    N=np.asarray(normal,float);T=thick*(.972+.059*np.cos(U*TAU*3.4+.61*V))
    outside=inside+T.reshape(-1,1)*N
    total=n*m;V0=np.concatenate((inside,outside));F=[];G=[]
    for j in range(m-1):
        for i in range(n-1):
            k=j*n+i;p=(k,k+1,k+1+n,k+n);F.append(p[::-1]);G.append(tuple(total+a for a in p))
    rim=list(range(n))+[j*n+n-1 for j in range(1,m)]+list(range(total-2,total-n-1,-1))+[j*n for j in range(m-2,0,-1)]
    for j,p in enumerate(rim):
        q=rim[(j+1)%len(rim)];F.append((p,q,q+total,p+total))
    UV=stack(U*uvscope,V*2.1).reshape(-1,2)
    return geom(V0,F+G,np.concatenate((UV,UV)))
def deck():
    P=((361.12,755.18,1013.25),(361.55,774.78,1020.15),(362.,780.89,1023.48),
       (362.56,780.61,1023.22),(363.38,778.45,1021.76),(363.54,764.88,1019.57))
    # A true straight-edged rounded rectangle. A superellipse made the
    # platform recede long before the corners, leaving the side headers loose.
    V=[];F=[];Q=np.linspace(0.,math.pi/2.,39);N=4*len(Q)
    for z,rx,ry in P:
        r=22.9-.53*(z-361.8)
        for j,(s,t) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=Q+j*math.pi/2.
            V.extend(stack(s*(rx-r)+r*np.cos(a),1.85+t*(ry-r)+r*np.sin(a),z+0.*a))
    for j in range(len(P)-1):F+=rows(j*N,(j+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    return geom(V,F)
def header(fn,norm):
    def f(u,h):
        o=fn(u,h);o[...,:]+=np.asarray(norm)*(.386+.202*np.sin(5.*h))[...,None]
        o[...,2]+=.93*S((.05-h)/.05);return o
    return panel(f,191,12,norm,7.91,1.59,(.001,.070))
def hem(fn,norm,N=200):
    def f(u,h):
        o=fn(u,h);o[...,:]+=np.asarray(norm)*(.60+.128*np.cos(16.*h))[...,None]
        o[...,2]-=.22*S((h-.95)/.05);return o
    return panel(f,N,14,norm,7.12,.915,(.946,1.))
def sew(fn,norm,count,h):
    G=[]
    for k in (h-.014,h+.014):
        for u in np.linspace(.014,.986,count):
            X=np.linspace(-.00312,.00312,9)
            v=fn(u+X,X*0.+k)+np.asarray(norm)*1.88
            v[:,2]+=.245*(1.-(X/.00312)**2)
            G.append(tube(np.c_[v,np.full(len(v),.449),np.full(len(v),.507)],main=(0.,0.,1.),path_n=None,n=11)[:2])
    return geom(*concat(G))
def front_welt(s):
    h=np.linspace(.014,.993,147);P=ret(h*0.+.006,h,s)
    return tube(np.c_[P,np.full(len(h),1.69),np.full(len(h),1.50)],main=(1.,0.,0.),path_n=None,n=20)
def open_back_bind():
    x=np.linspace(-769.2,769.2,167);y=x*.0+YH+2.5
    z=x*.0+363.61+.42*np.sin(2.*TAU*x/1539.)
    return tube(np.c_[x,y,z,np.full(len(x),1.82),np.full(len(x),1.03)],main=(0.,0.,1.),path_n=None,n=26)
def texture_rest(s):
    P=((360.49,97.12,35.57),(360.58,101.76,38.49),(360.91,103.21,39.75),
       (361.47,102.78,39.56),(361.87,100.75,38.12),(362.08,93.02,34.11))
    return disc(P,(s*623.8,-887.99,0.),118,2,False,.375)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Independent_washable_under_bed_cotton_platform","deck",deck())
    A("Free_head_edge_thin_binding_only_no_drop","header",open_back_bind())
    for sg,k in ((-1,"L"),(1,"R")):
        S0=lambda u,h: side(u,h,sg);O=lambda u,h: ret(u,h,sg)
        A(f"Side_{k}_full_drop_closed_woven_linen","linen",panel(S0,247,76,(sg,0.,0.),10.71))
        A(f"Side_{k}_rolled_hem_closed_turn","linen",hem(S0,(sg,0.,0.),243))
        A(f"Side_{k}_integral_top_under_deck_facing","header",header(S0,(sg,0.,0.)))
        A(f"Side_{k}_double_real_visible_hem_stitches","stitch",sew(S0,(sg,0.,0.),117,.962))
        A(f"Side_{k}_separate_overlapping_foot_return","linen",panel(O,91,76,(sg,0.,0.),.83))
        A(f"Side_{k}_true_turned_return_hem","linen",hem(O,(sg,0.,0.),98))
        A(f"Side_{k}_upright_foot_corner_binding","header",front_welt(sg))
        A(f"Head_{k}_subtle_grip_integral_cotton_sew_patch","back",texture_rest(sg))
    A("Foot_full_drop_closed_linen_box_pleat_counterface","linen",panel(foot,247,76,(0.,1.,0.),8.14))
    A("Foot_rolled_true_hem_turn","linen",hem(foot,(0.,1.,0.),235))
    A("Foot_top_under_deck_facing","header",header(foot,(0.,1.,0.)))
    A("Foot_double_real_visible_stitch_rows","stitch",sew(foot,(0.,1.,0.),104,.963))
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
    u=a.uv_layers.new(name="Soil Oat / directionally mapped original linen and percale")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Independent tailored bed skirt with free head edge; the bed is not an exported part."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if "full_drop" in name:o["true_closed_linen_wall"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def section(Q,h,ax=2):return cut(Q[1],float(h),ax)
def thickness_and_folds(Q):
    H=Q["Foot_full_drop_closed_linen_box_pleat_counterface"]
    W=[];R=[];B=[];mins=[]
    for j,k in ((-1,"L"),(1,"R")):
        T=Q[f"Side_{k}_full_drop_closed_woven_linen"]
        for z in np.linspace(69.129,308.917,29):
            S0=section(T,z)
            assert len(S0)>455
            for y in np.linspace(-912.75,888.65,33):
                q=line(S0[:,:,::-1],y)
                assert len(q)==2 and 1.157<q[-1]-q[0]<1.63,(k,z,y,q)
                W.append(float(q[-1]-q[0]))
            depth=float(np.ptp(S0[:,:,0]))
            assert depth>17.9,(k,z,depth);R.append(depth)
        floor=Q[f"Side_{k}_rolled_hem_closed_turn"][0][:,2]
        assert floor.min()>24.1 and floor.max()<60.7,(k,floor.min(),floor.max())
        mins.append((float(floor.min()),float(floor.max())))
    for z in np.linspace(70.127,309.327,31):
        S0=section(H,z)
        for x in np.linspace(-693.63,691.83,29):
            q=line(S0,x);assert len(q)==2 and 1.161<q[-1]-q[0]<1.65,(z,x,q)
            W.append(float(q[-1]-q[0]))
        d=float(np.ptp(S0[:,:,1]))
        assert d>19.6,(z,d);B.append(d)
    return W,R,B,mins
def corners(Q):
    T=[];N=[];W=[]
    for sg,k in ((-1,"L"),(1,"R")):
        S=Q[f"Side_{k}_full_drop_closed_woven_linen"]
        R=Q[f"Side_{k}_separate_overlapping_foot_return"]
        F=Q["Foot_full_drop_closed_linen_box_pleat_counterface"]
        for z in np.linspace(68.242,326.22,53):
            a=section(S,z);b=section(R,z);c=section(F,z)
            lo=max(float(a[:,:,1].min()),float(b[:,:,1].min()))
            hi=min(float(a[:,:,1].max()),float(b[:,:,1].max()))
            assert hi-lo>94.02,(k,z,lo,hi)
            T.append(hi-lo)
            for y in np.linspace(YF-77.31,YF-13.59,19):
                A=line(a[:,:,::-1],y);B=line(b[:,:,::-1],y)
                assert len(A)==len(B)==2,(k,y,z,A,B)
                gap=float((B.min()-A.max()) if sg>0 else (A.min()-B.max()))
                assert 8.47<gap<23.6,(k,z,y,gap)
                N.append(gap)
            tangent=ret(.001, (ZTOP-z)/(ZTOP-30.91),sg)
            f=(c.reshape(-1,2));a0=float(np.linalg.norm(f-tangent[:2],axis=1).min())
            assert a0<4.84,(k,z,a0)
            W.append(a0)
    return T,N,W
def platform(Q):
    C=Q["Independent_washable_under_bed_cotton_platform"]
    d=section(C,362.07)
    X=[];Y=[]
    for sg,k in ((-1,"L"),(1,"R")):
        o=Q[f"Side_{k}_integral_top_under_deck_facing"];R=section(o,362.33)
        for y in np.linspace(-813.22,828.31,43):
            x=line(R[:,:,::-1],y);p=line(d[:,:,::-1],y)
            assert len(x)==len(p)==2
            w=float(p.max()-x.min() if sg>0 else x.max()-p.min())
            assert .795<w<5.12,(k,y,w,x,p);X.append(w)
    F=section(Q["Foot_top_under_deck_facing"],362.37)
    for x in np.linspace(-678.76,680.14,47):
        a=line(F,x);b=line(d,x)
        assert len(a)==len(b)==2,(x,a,b)
        y=float(b.max()-a.min())
        assert 1.63<y<6.4,(x,y,a,b);Y.append(y)
    # Neither cloth nor a cosmetic wall spans the exposed head edge.
    for x in np.linspace(-681.4,681.7,39):
        for n in ("Foot_full_drop_closed_linen_box_pleat_counterface","Side_L_full_drop_closed_woven_linen",
                  "Side_R_full_drop_closed_woven_linen"):
            v=Q[n][0]
            assert not (((abs(v[:,0]-x)<.78)&(abs(v[:,1]-YH)<1.43)&(v[:,2]<320.)).any())
    return X,Y
def stitch_views(Q):
    S=[]
    for sg,k in ((-1,"L"),(1,"R")):
        O=Q[f"Side_{k}_double_real_visible_hem_stitches"]
        for u in np.linspace(.014,.986,117):
            p=side(u,.948,sg);t=side(u,.976,sg)
            h=section(O,p[1]+.097,1);q=section(O,t[1]-.071,1)
            assert len(h)>24 and len(q)>24,(k,u,len(h),len(q))
            S.append(float(h[:,:,1].max()-h[:,:,1].min()))
    R=Q["Foot_double_real_visible_stitch_rows"]
    for u in np.linspace(.014,.986,104):
        p=foot(u,.949);q=section(R,p[0]+.12,0)
        assert len(q)>24,(u,len(q))
        S.append(float(q[:,:,1].max()-q[:,:,1].min()))
    return S
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==22,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);z=vol(v,f)
        assert q==r==0 and z>.07 and np.isfinite(v).all(),(n,q,r,z)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,volume_mm3=z,
                                   dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D)
    wall,sideF,footF,hems=thickness_and_folds(Q)
    T,N,W=corners(Q);A0,B=platform(Q);S=stitch_views(Q)
    V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,three_sided_deck_skirt_and_corners=
       dict(world_size_mm=np.ptp(V,axis=0).tolist(),actual_linen_wall_section_count=len(wall),actual_linen_wall_mm=[min(wall),max(wall)],
        actual_side_fold_depth_range_mm=[min(sideF),max(sideF)],actual_foot_fold_depth_range_mm=[min(footF),max(footF)],
        turned_hem_floor_position_by_side_mm=hems,risers_not_included=True,
        overlapping_corner_section_count=len(T),actual_overlapping_corner_y_extent_mm=[min(T),max(T)],
        corner_two_separate_plane_band_probes=len(N),actual_corner_gap_mm=[min(N),max(N)],
        corner_end_fold_near_attachment_mm=[min(W),max(W)],genuine_under_mattress_anchor_facing_sections=len(A0)+len(B),
        real_woven_double_hem_stitch_probes=len(S),scope="Digital linen-only asset; bed and mattress are not delivered."),
        blender=bpy.app.version_string)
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
















def staging(props):
    wood=woven("Stage only / old unlabeled ash bed frame",(.125,.082,.050),.651,.0,"wood")
    mat=woven("Stage only / cocoa taupe ticking mattress",(.196,.160,.136),.878,.30,"linen")
    cover=woven("Stage only / washed warm willow quilt top",(.138,.186,.145),.86,.28,"linen")
    pill=woven("Stage only / russet pillow context",(.308,.190,.127),.874,.23,"linen")
    fm=oval((0.,2.8,311.4),(750.70,997.2,50.86),.219,n=169)
    props.append(obj("Stage only / subdued solid bed frame underneath",fm,[wood]))
    p=((363.53,734.2,981.07),(363.91,746.31,990.61),(366.82,761.39,1001.77),
       (374.99,766.81,1004.21),(390.62,768.35,1005.02),(508.07,768.21,1005.40),
       (516.17,765.74,1003.82),(522.91,754.44,994.29),(524.04,740.31,981.09))
    props.append(obj("Stage only / firm mattress above cotton skirt deck",disc(p,(0.,2.1,0.),173,2,False,.208),[mat]))
    props.append(obj("Stage only / warm willow tailored bedcover",
                     oval((0.,112.29,524.18),(770.09,896.97,15.43),.213,n=165),[cover]))
    for s in (-1,1):
        props.append(obj("Stage only / no-brand bed pillow",oval((s*374.64,-765.81,554.18),(316.04,194.,43.7),.24,n=141),[pill]))
    for x in (-650.9,650.9):
        for y in (-821.59,818.28):
            props.append(obj("Stage only / structural bed foot hidden by skirt",oval((x,y,207.1),(34.,33.,145.19),.62,n=134),[wood]))
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view in ("use","corner","detail"):staging(props)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=16.,location=(0.,0.,.00002))
    stage=bpy.data.materials.new("Stage only / muted ginger-cocoa wall and ground")
    stage.diffuse_color=(.034,.021,.025,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.034,.022,.025,1.);p.inputs["Roughness"].default_value=.870
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=706.;b.inputs["Strength"].default_value=.143;b.inputs["Distance"].default_value=.000134
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lamps=(
        ("Raking warm side daylight opens the linen pleats",(1.4,1.37,1.24),283.,.82,1.24,(1.,.941,.878)),
        ("Deep foil uplight separates the hem and floor",(-1.318,.8,.552),130.,.748,.489,(1.,.861,.750)),
        ("Faint soft purple-grey shadow return",(.92,-1.26,1.22),94.,.835,1.14,(.911,.938,1.)),
        ("Warm back softness to expose the open head",(-.98,-1.1,.766),57.,.583,.834,(1.,.873,.797)),
    )
    target=(0.,.117,.247)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / warm low bedroom bounce");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.443,.372,.379,1.);p.inputs["Strength"].default_value=.095
    d=bpy.data.cameras.new("Soil Oat / tailored three-sided linen skirt");d.type="ORTHO";d.clip_start=.002;d.clip_end=17.
    o=bpy.data.objects.new("Soil Oat / tailored three-sided linen skirt",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(2.36,2.74,2.14);aim(o,(0.,.005,.195));framed(o,parts,aspect)
    elif view=="use":
        o.location=(2.66,2.77,1.89);aim(o,(0.,.058,.3));framed(o,parts+props,aspect)
    elif view=="back":
        o.location=(1.944,-2.44,1.431);aim(o,(0.,-.008,.208));framed(o,parts,aspect)
    elif view=="side":
        o.location=(2.44,.272,.896);aim(o,(0.,.021,.173));framed(o,parts,aspect)
    elif view=="detail":
        o.location=(.419,1.696,.447);aim(o,(.314,1.025,.179));d.ortho_scale=.551
    else:
        o.location=(1.426,1.723,.592);aim(o,(.772,.995,.208));d.ortho_scale=.812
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
    p.add_argument("view",choices=("hero","detail","use","corner","side","back"),nargs="?")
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
