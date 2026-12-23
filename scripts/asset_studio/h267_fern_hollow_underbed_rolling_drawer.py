"""H267 Fern Hollow: original single side-pull rolling under-bed drawer.
Function and proportions references only, not vendor model copies:
https://www.ikea.com/jp/en/p/gullaberg-bed-storage-box-set-of-2-white-80608198/
https://www.ikea.com/us/en/p/songesand-bed-frame-with-2-storage-boxes-brown-s19241132/
One shallow independent tray moves on its own ground wheels, not on cabinet
slides. Rounded wooden shell, solid floor, soft removable lining and a true
front opening. Digital bedding and bed actors are display only.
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

ASSET="H267";STEM="h267_fern_hollow_underbed_rolling_drawer";M=.001;TAU=math.tau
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






FZ=123.8;FX=324.4;WZ=22.26;PULL=402.
WHEELS=((227.,-309.),(227.,309.),(-227.,-309.),(-227.,309.))
MATS={
 "oak":("Fern Hollow / warmed sleek honey oak under-bed furniture",(.354,.212,.112),.507,.0,"wood"),
 "layer":("Fern Hollow / warm pale layered birch veneer",(.321,.237,.156),.552,.0,"alder"),
 "warmrim":("Fern Hollow / smoked bronze easy grip anodized reveal",(.258,.146,.084),.459,.0,"bronze"),
 "felt":("Fern Hollow / woven warmer fern charcoal liner",(.121,.157,.105),.878,.22,"linen"),
 "dark":("Fern Hollow / felted matte rubber wheel tread",(.084,.060,.043),.729,.0,"rubber"),
 "metal":("Fern Hollow / muted warm metal receiver and axle",(.289,.191,.109),.403,.0,"brass"),
 "fork":("Fern Hollow / satin warm charcoal mounting support",(.126,.085,.056),.649,.0,"base"),
}
def sh(P,C=(0.,0.,0.),n=132,e=.32,axis=2,loop=False,UV="side"):
    a=np.arange(n)*TAU/n;dx=np.sign(np.cos(a))*abs(np.cos(a))**e;dy=np.sign(np.sin(a))*abs(np.sin(a))**e
    v=[];f=[]
    for z,rx,ry in P:
        x=dx*rx;y=dy*ry;a0=z+0.*x
        v.extend(stack(x,y,a0) if axis==2 else stack(x,a0,y) if axis==1 else stack(a0,x,y))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(np.asarray(v)+np.asarray(C),f)
    if UV=="f":J=stack((V[:,2]-40.)/134.,(V[:,1]+390.)/531.)
    elif UV=="wood":J=stack((V[:,0]+335.)/675.,(V[:,1]+388.)/521.)
    else:J=stack(np.tile(a/TAU,len(P)),V[:,axis]/137.)
    return V,F,J
def steps(P,N=184):
    P=np.asarray(P,float);D=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]
    t=np.linspace(0.,D[-1],N)
    return np.stack([cubic(t,D,P[:,i]) for i in range(P.shape[1])],axis=-1)
def wrap():
    P=((318.12,-372.81,8.89,58.4),(286.11,-372.82,9.47,61.11),(158.02,-372.96,9.61,62.61),
       (-49.5,-372.83,9.60,62.42),(-226.64,-372.63,9.58,62.15),
       (-287.85,-371.04,9.64,61.84),(-300.7,-367.71,9.65,61.37),(-307.94,-363.37,9.64,61.24),
       (-317.86,-353.77,9.63,61.19),(-323.21,-342.78,9.58,61.30),(-325.40,-327.45,9.62,61.86),
       (-326.12,-207.21,9.65,62.47),(-326.42,0.,9.62,62.71),
       (-326.12,207.21,9.65,62.47),(-325.40,327.45,9.62,61.86),(-323.21,342.78,9.58,61.30),
       (-317.86,353.77,9.63,61.19),(-307.94,363.37,9.64,61.24),(-300.7,367.71,9.65,61.37),
       (-287.85,371.04,9.64,61.84),(-226.64,372.63,9.58,62.15),(-49.5,372.83,9.60,62.42),
       (158.02,372.96,9.61,62.61),(286.11,372.82,9.47,61.11),(318.12,372.81,8.89,58.4))
    V=[];F=[];X=steps(P,291);T=unit(np.gradient(X[:,:2],axis=0));N=126;a=np.arange(N)*TAU/N
    c=np.sign(np.cos(a))*abs(np.cos(a))**.329;s=np.sign(np.sin(a))*abs(np.sin(a))**.344
    for i,(x,y,w,h) in enumerate(X):
        v=np.array((-T[i,1],T[i,0]))
        V.extend(stack(x+c*w*v[0],y+c*w*v[1],111.82+h*s))
    for r in range(len(X)-1):F+=rows(r*N,(r+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    v,f=data(V,F)
    return v,f,stack((v[:,2]-44.)/143.,np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(X[:,:2],axis=0),axis=1))]/541.,N))
def base():
    P=((41.7,306.,358.7),(41.72,317.85,366.65),(42.28,323.41,370.29),
      (44.13,327.71,372.18),(46.18,328.11,372.25),(58.01,328.08,372.23),
      (60.86,326.22,370.52),(62.28,323.90,368.44),(62.41,307.4,353.7))
    return sh(P,n=204,e=.234,UV="wood")
def felt():
    P=((62.02,297.9,346.4),(62.26,307.77,355.31),(63.42,311.89,359.17),
      (64.95,312.48,360.43),(65.62,311.91,359.59),(66.08,308.25,357.67),
      (66.21,298.62,347.84),(66.21,284.54,331.12))
    return sh(P,(-2.8,0.,0.),184,.238,UV="wood")
def front():
    n=244;a=np.arange(n)*TAU/n
    Y=387.29*np.sign(np.cos(a))*abs(np.cos(a))**.315
    Z=65.59*np.sign(np.sin(a))*abs(np.sin(a))**.34+110.23
    O=stack(Y,Z);C=np.asarray((0.,FZ));D=unit(O-C);function=lambda x,y:C+D*(abs(D[:,0]/x)**3.15+abs(D[:,1]/y)**3.15)[:,None]**(-1./3.15)
    A=function(70.48,16.84);V=[];F=[]
    def S0(x,P):V.extend(stack(x+0.*P[:,0],P[:,0],P[:,1]))
    for x,y,z in ((324.22,64.30,11.42),(327.11,65.03,12.17),(330.28,66.68,13.89),
                  (332.78,68.58,15.32),(334.01,70.48,16.84)):
        S0(x,function(y,z))
    for q in np.r_[np.linspace(.011,.945,58),.974,.988,1.]:
        H=A*(1.-q)+q*O
        S0(334.15-2.28*S((q-.947)/.053),H)
    for w,z in ((330.61,1.),(328.08,1.001),(324.48,1.002),(318.18,1.001),
       (311.45,.999),(308.79,.996),(306.75,.990)):
        S0(w,(O-np.array((0.,110.23)))*z+np.array((0.,110.23)))
    B=function(68.33,14.89);O1=O*np.array((.99,.99))+np.array((0.,1.1023))
    for q in np.r_[1.,.978,np.linspace(.948,.0,42)]:
        S0(305.82+.694*S((q-.936)/.064),q*O1+(1.-q)*B)
    for x,y,z in ((306.04,67.71,14.37),(307.14,66.71,13.52),(309.12,65.18,12.23),
       (311.56,64.21,11.72),(313.29,64.14,11.38),(317.3,64.17,11.31),(319.82,64.20,11.33)):
        S0(x,function(y,z))
    for k in range(len(V)//n):F+=rows(k*n,((k+1)%(len(V)//n))*n,n)
    v,f=data(V,F);return v,f,stack((v[:,2]-43.)/139.,(v[:,1]+388.)/472.)
def pocket():
    # True clear grip: a thin eased inlay held on the exterior chamfer only.
    P=((330.99,64.46,11.85),(332.44,64.76,12.22),(333.41,65.37,12.75),
       (334.32,66.49,13.56),(334.74,68.18,14.76),(334.59,70.12,16.2),
       (334.06,70.61,16.57),(333.35,69.77,15.81),(332.06,68.18,14.22),
       (330.99,66.83,13.16))
    return sh(P,(0.,0.,FZ),158,.628,0,True,"f")
def tread(x,y):
    P=((-9.40,14.51,14.51),(-9.59,17.78,17.78),(-9.62,19.32,19.32),(-9.46,20.65,20.65),
      (-8.49,21.56,21.56),(-7.12,22.11,22.11),(-5.24,22.26,22.26),(-3.11,22.26,22.26),
      (3.11,22.26,22.26),(5.24,22.26,22.26),(7.12,22.11,22.11),(8.49,21.56,21.56),
      (9.46,20.65,20.65),(9.62,19.32,19.32),(9.59,17.78,17.78),(9.4,14.51,14.51),
      (8.90,14.24,14.24),(7.84,14.14,14.14),(0.,14.08,14.08),(-7.84,14.14,14.14),(-8.90,14.24,14.24))
    return sh(P,(x,y,WZ),120,1.,1,True)
def hub(x,y):
    A=((-9.83,4.45),(-9.52,4.40),(-8.08,4.32),(-5.27,4.28),(5.27,4.28),
      (8.08,4.32),(9.52,4.40),(9.83,4.45),(9.96,6.7),(9.87,9.32),(9.65,11.31),
      (9.27,14.64),(8.71,14.95),(7.13,15.13),(0.,15.12),(-7.13,15.13),
      (-8.71,14.95),(-9.27,14.64),(-9.65,11.31),(-9.87,9.32),(-9.96,6.7))
    return sh([(u,d,d) for u,d in A],(x,y,WZ),112,1.,1,True)
def axle(x,y):
    A=((-16.95,4.1),(-16.84,5.11),(-16.52,5.66),(-16.12,5.61),(-15.91,4.13),
       (-15.61,4.02),(-10.26,4.03),(0.,4.03),(10.26,4.03),(15.61,4.02),(15.91,4.13),
       (16.12,5.61),(16.52,5.66),(16.84,5.11),(16.95,4.1))
    return sh([(u,d,d) for u,d in A],(x,y,WZ),108,1.,1)
def ear(x,y,sg):
    A=((10.36,4.49),(10.53,4.34),(11.05,4.29),(14.1,4.26),(15.46,4.29),
       (15.76,4.47),(15.88,5.69),(15.82,6.81),(15.46,8.03),(14.72,8.72),
       (11.18,8.66),(10.59,7.90),(10.37,6.72))
    return sh([(sg*u,d,d) for u,d in A],(x,y,WZ),108,1.,1,True)
def fork(x,y,sg):
    P=((26.87,5.02,1.36),(27.69,6.59,1.92),(28.8,7.42,2.56),
       (31.41,8.06,2.64),(34.08,8.96,2.98),(37.47,10.12,3.01),
       (43.24,11.76,3.23),(45.65,12.19,3.41),(46.57,9.18,2.99))
    return sh(P,(x,y+12.54*sg,0.),100,.446)
def saddle(x,y):
    P=((39.76,12.53,16.19),(40.42,17.63,18.18),(41.31,20.52,19.38),(43.42,22.17,20.68),
       (46.28,22.12,20.68),(47.7,19.56,19.37),(47.97,12.54,13.8))
    return sh(P,(x,y,0.),116,.349)
def stamp(x,y,z,nm):
    P=((-1.31,3.91,3.91),(-1.2,5.68,5.68),(-.22,6.2,6.2),(.77,5.82,5.82),
       (1.14,4.75,4.75),(1.19,3.89,3.89))
    return sh(P,(x,y,z),83,1.,nm)
def stage_bed():
    P=((232.31,749.8,676.19),(233.39,812.3,691.84),(239.52,835.45,700.82),
       (249.32,849.02,707.19),(293.19,851.21,709.07),(337.62,850.89,708.64),
       (350.73,842.46,699.85),(354.61,806.86,668.96),(354.84,725.31,602.82))
    return sh(P,(-515.,0.,0.),188,.378,UV="wood")
def stage_mat():
    P=((350.71,763.6,649.73),(351.72,799.12,674.17),(358.75,831.54,690.25),
       (368.56,846.78,701.32),(398.93,849.71,704.94),(456.26,848.48,704.05),
       (485.63,846.29,700.47),(502.52,827.32,686.84),(513.04,768.23,651.39),
       (514.41,715.63,613.62))
    return sh(P,(-515.,0.,0.),214,.379)
def stage_leg(x,y):
    P=((0.,44.29,44.32),(.11,47.63,45.68),(4.78,49.8,47.82),(11.49,50.02,49.41),
       (152.29,57.22,56.81),(240.83,58.11,57.72),(250.71,48.4,49.04))
    return sh(P,(x,y,0.),130,.33,UV="wood")
def pillow(x,y,large):
    z=66.21;u=1. if large else .67
    P=((z,126.2*u,96.92*u),(z+.85,151.38*u,109.77*u),(z+4.15,169.2*u,123.14*u),
       (z+10.38,181.9*u,127.73*u),(z+23.3*u,184.4*u,128.6*u),(z+39.2*u,182.97*u,126.83*u),
       (z+55.7*u,176.73*u,119.6*u),(z+66.3*u,165.44*u,116.82*u),(z+70.41*u,138.81*u,98.72*u),
       (z+71.03*u,105.44*u,75.21*u))
    return sh(P,(x,y,0.),174,.316)
def design():
    yield "Box_three_sides_continuous_soft_bent_oak_surround","oak",wrap(),None
    yield "Box_sealed_real_thick_drop_in_floor","layer",base(),None
    yield "Box_true_cut_through_front_drawer_face","oak",front(),None
    yield "Box_satin_eased_recessed_through_pull_surround","warmrim",pocket(),None
    yield "Box_independent_low_soft_fern_liner","felt",felt(),None
    for j,y in enumerate((-350.,350.)):
        yield f"Box_inside_joint_cap_{j+1:02}","warmrim",stamp(309.05,y,55.43,0),None
    for i,(x,y) in enumerate(WHEELS,1):
        yield f"Tread_{i:02}_independent_soft_crown","dark",tread(x,y),None
        yield f"Hub_{i:02}_real_axle_tube_bore","metal",hub(x,y),None
        yield f"Axle_{i:02}_one_continuous_shaft","metal",axle(x,y),None
        yield f"Mount_{i:02}_low_caster_mounting_pad","fork",saddle(x,y),None
        for k,v in enumerate((-1.,1.)):
            yield f"Ear_{i:02}_{k+1:02}_true_bored_fork_mount","fork",ear(x,y,v),None
            yield f"Fork_{i:02}_{k+1:02}_physical_load_path","fork",fork(x,y,v),None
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
    u=a.uv_layers.new(name="Fern Hollow / grain along timber and milled drawer edges UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Single underbed rolling drawer, no rail, bedding, or bed in the shipped asset."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Tread_'):o['independent_rolling_tread']=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H267 BUILD COMPLETE",out,flush=True)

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



def check(Q):
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    SHELL="Molded_rigid_U_trough_true_rounded_open_shell";P=T(SHELL);A=V(SHELL)
    size=np.ptp(A,axis=0)
    assert 111.0<size[0]<120.9 and 219.2<size[1]<222.2 and 56.4<size[2]<68.7,size
    th=[];spans=[]
    for y in (-102.14,-86.48,-75.59,-52.08,-38.31,-23.89,-5.49,11.64,26.07,
              40.11,57.68,69.83,83.16,98.23,106.20):
        q=cut(P,y,1)
        a=line(q,.0131)
        assert len(a)==2,(y,a,"one open channel at centre, not two sheets or solid plug")
        d=float(a[1]-a[0]);assert 2.912<d<3.42,(y,d,a)
        th.append(d)
        z=float(a[1]+(.56*conf(y)[1]))
        b=line(q[:,:,::-1],z)
        assert len(b)==4,(y,z,b)
        w=float(b[2]-b[1]);assert 48.1<w<101.5,(y,w,z,b)
        spans.append(w)
    allCord=[];allHandles=[];allCaps=[];scene=[]
    for si,n in ((-1,"Left"),(1,"Right")):
        R=T(n+"_Continuous_braided_rope");C=V(n+"_Continuous_braided_rope")
        U=T(n+"_Molded_true_rope_eyelet");H=T(n+"_Built_up_foam_handle_through_bore")
        S=T(n+"_Anchor_terminal_true_bored_stop");E=T(n+"_Cushion_grip_terminal_retainer")
        x=si*ANCHX;g=si*GRIPX
        b0=[];b1=[];caps=[]
        for y in (-93.811,-92.329,-91.173,-89.567,-88.319,-87.774,-87.239):
            q=cut(R,y,1);a=cut(U,y,1)
            b0+=gaps(a,q,np.asarray((x,ANCHZ)),47,1.72,2.46,"true pull-cord eyelet",(n,y))
            hoop=cut(P,y,1);assert not segment_cross(q,hoop),(n,y,"cord interferes with hard shell")
        for y in (-522.831,-516.547,-492.157,-471.31,-448.49,-441.231,-439.112):
            q=cut(R,y,1);s=cut(H,y,1)
            b1+=gaps(s,q,np.asarray((g,GRIPZ)),47,.358,.875,"cushion handle slip", (n,y))
        for y in (-86.133,-84.73,-83.733,-83.241):
            q=cut(R,y,1);a=cut(S,y,1)
            caps+=gaps(a,q,np.asarray((x,ANCHZ)),39,.146,.569,"anchored cord stopper pocket",(n,y))
        # Intentional rounded cord terminal is narrower than the loaded core.
        # Audit this dead-end relief separately from the working cylindrical fit.
        y0=-82.679
        soft_end=gaps(cut(S,y0,1),cut(R,y0,1),np.asarray((x,ANCHZ)),39,.491,.877,"rounded inner dead-end relief",(n,y0))
        for y in (-525.113,-526.829,-528.587,-530.389):
            q=cut(R,y,1);a=cut(E,y,1)
            caps+=gaps(a,q,np.asarray((g,GRIPZ)),39,.137,.64,"terminal plug true core passage",(n,y))
        r=V(n+"_Anchor_terminal_true_bored_stop");d=V(n+"_Molded_true_rope_eyelet")
        axial_gap=float(r[:,1].min()-d[:,1].max())
        assert .072<axial_gap<.128 and np.ptp(r[:,0])>11.5,(n,axial_gap,np.ptp(r[:,0]))
        R=rope_axis(si);length=float(np.linalg.norm(np.diff(R,axis=0),axis=1).sum())
        assert 520.<length<750.,(n,length)
        scene.append(dict(side=n,braid_path_length_mm=length,stop_seat_axial_relief_mm=axial_gap,
                          clear_eye_probe_count=len(b0),true_handle_bore_probe_count=len(b1),real_stop_pocket_probe_count=len(caps),
                          rounded_terminal_relief_mm=[min(soft_end),max(soft_end)]))
        allCord.extend(b0);allHandles.extend(b1);allCaps.extend(caps)
    padp=V("Inlaid_non_slip_underbody_sock_traction_pad")
    assert padp[:,2].min()<-.031 and np.ptp(padp[:,0])>34.5 and np.ptp(padp[:,1])>37.0,(padp[:,2].min(),np.ptp(padp,axis=0))
    v,f,u=gauge();G=triangles(v,f)
    drift=[];count=0
    for d in np.linspace(-61.,0.,17):
        lower=max(float(A[:,1].min()),float(v[:,1].min())+d)
        upper=min(float(A[:,1].max()),float(v[:,1].max())+d)
        lower+=.30;upper-=.30
        assert lower<upper
        c0=0
        for y in lower + (upper-lower)*(np.arange(24)+.417)/24.:
            B=cut(P,y,1);C0=cut(G,y-d,1)
            assert len(B) and len(C0) and not segment_cross(B,C0),(float(d),float(y),"the insertion gauge strikes the real U trough")
            c0+=1
        drift.append(dict(insertion_offset_mm=float(d),separate_mesh_sections=c0))
        count+=c0
    (sv,sf,u),si=soft_witness_sock();S=triangles(sv,sf);dw=[]
    for y in np.linspace(-35.4,108.83,49)+.0183:
        R=cut(P,y,1);B=cut(S,y,1)
        assert len(R)>48 and len(B)>45
        assert not segment_cross(R,B),("decorative sock witness penetrates forming plastic",float(y))
        if 11.<y<95.:dw.append(y)
    return dict(shell_world_mm=size.tolist(),shell_real_center_wall_range_mm=[min(th),max(th)],
       measured_channel_opening_width_range_mm=[min(spans),max(spans)],cord_eye_radial_gap_mm=[min(allCord),max(allCord)],
       foam_handle_radial_fit_mm=[min(allHandles),max(allHandles)],hardware_end_pocket_radial_gap_mm=[min(allCaps),max(allCaps)],
       tether_assembly=scene,abstract_insertion_gauge_positions=17,collision_free_real_insertion_sections=count,
       rigid_tapered_form_rigid_insertion_travel_mm=61.,nonintersection_sock_overlay_sections=49,
       armature_inside_witness_not_exported="Dressing gauge and layered sock are not part of shipped meshes.")


def local(Q,z,a):
    u,t=loc(a);w=Q.copy();w[...,2]-=z
    return np.stack((w@t,w[...,2],w@u),axis=-1)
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












def auth(g):
    v,f,uv=g;return triangles(np.asarray(v*M,dtype=np.float32).astype(float)*1000.,f)
def col(C,xy,lo,hi):
    h=C.hits(xy,lo,hi)
    assert len(h)>=2,(xy,h,lo,hi)
    return h[0],h[-1]
def proof(Q):
    FV,F=Q["Box_true_cut_through_front_drawer_face"];rV,RT=Q["Box_satin_eased_recessed_through_pull_surround"]
    UBV,U=Q["Box_three_sides_continuous_soft_bent_oak_surround"]
    BS,BB=Q["Box_sealed_real_thick_drop_in_floor"];PS,PT=Q["Box_independent_low_soft_fern_liner"]
    c=Columns(BB,19.);cloth=Columns(PT,17.);center=np.array((0.,FZ))
    G=[];forged=0;th=[]
    for x in np.linspace(307.03,333.67,46):
        P=cut(F,x,0);b=P[np.linalg.norm(P.mean(axis=1)-center,axis=1)<83.]
        assert len(b)>60,(x,len(b))
        d=[radial(b,center,np.array(t)) for t in ((1.,0.),(-1.,0.),(0.,1.),(0.,-1.))]
        assert all(v is not None for v in d),(x,d)
        assert 127.4<d[0]+d[1]<141.4 and 22.53<d[2]+d[3]<33.8,(x,d)
        G.append((d[0]+d[1],d[2]+d[3]))
        for t in (np.arange(72)+.196)*TAU/72.:
            h=radial(b,center,np.array((np.cos(t),np.sin(t))))
            assert h is not None and 11.24<h<71.33
            forged+=1
    J=F[:,:,[1,2,0]];K=RT[:,:,[1,2,0]];W=Columns(J,8.0);Z=Columns(K,5.0)
    for dz in np.linspace(-9.,9.,29):
        for y in np.linspace(-60.28,60.35,53):
            if abs(y/61.9)**3.15+abs(dz/10.6)**3.15>.969:continue
            hh=W.hits((y,FZ+dz),301.,339.);zz=Z.hits((y,FZ+dz),301.,339.)
            assert len(hh)==len(zz)==0,(y,dz,hh,zz)
            th.append((y,dz))
    V=cut(U,110.23,2)
    wall=[];rear=[]
    for x in np.linspace(-282.7,287.63,77):
        t=line(V,x)
        assert len(t)==4 and t[0]<-371. and t[-1]>371.
        D=[t[1]-t[0],t[-1]-t[-2]]
        assert all(17.7<g<20.11 for g in D),(x,t)
        wall.extend(D)
    for y in np.linspace(-282.23,282.67,77):
        t=line(V[:,:,::-1],y)
        assert len(t)==2 and 17.8<t[-1]-t[0]<20.7,(y,t)
        rear.append(float(t[-1]-t[0]))
    assert segment_cross(V,cut(F,110.23,2)),"the front actually overlaps and joins both wood side walls"
    assert sum(segment_cross(cut(BB,x,0),cut(U,x,0)) for x in np.linspace(-241.57,229.26,25))>=24
    cavity=[];floor_p=[]
    for x in np.linspace(-274.62,298.51,31):
        for y in np.linspace(-337.22,338.02,35):
            z0,z1=col(c,(x,y),40.1,69.)
            # The structural floor reaches the corners. The liner has its
            # own rolled-in corners and is sampled separately on its flat field.
            assert 19.01<z1-z0<21.1,(x,y,z0,z1)
            floor_p.append(float(z1-z0))
            if (abs((x+2.8)/298.)**8+abs(y/346.)**8)>.91:continue
            p0,p1=col(cloth,(x,y),59.,71.)
            assert z0<p0<z1<p1,(x,y,z0,z1,p0,p1)
            cavity.append(float(p1-z0))
    assert len(cavity)>938
    results=[];contact=[];at=71
    for i,(x,y) in enumerate(WHEELS,1):
        WV,WT=Q[f"Tread_{i:02}_independent_soft_crown"]
        HT=Q[f"Hub_{i:02}_real_axle_tube_bore"][1];AT=Q[f"Axle_{i:02}_one_continuous_shaft"][1]
        MX=Q[f"Mount_{i:02}_low_caster_mounting_pad"][1]
        m=Columns(MX,7.2);c0=np.array((x,WZ));q=[]
        for n,y0,y1 in ((f"Hub_{i:02}_real_axle_tube_bore",y-9.31,y+9.31),
             (f"Ear_{i:02}_01_true_bored_fork_mount",y-15.3,y-10.82),
             (f"Ear_{i:02}_02_true_bored_fork_mount",y+10.82,y+15.3)):
            T=Q[n][1]
            for Y in np.linspace(y0,y1,19):
                A=cut(T,Y,1);Q0=cut(AT,Y,1)
                q+=gaps(A,Q0,c0,82,.198,.457,"shaft rotating in stored REAL bores",(n,Y),outer=True)
                assert not segment_cross(A,Q0)
        # Wheel tire is a continuous soft moulding overlapped into its own hub.
        for Y in np.linspace(y-8.71,y+8.71,12):
            S0=cut(HT,Y,1);W0=cut(WT,Y,1)
            for aa in (np.arange(62)+.3)*TAU/62.:
                d=np.asarray((np.cos(aa),np.sin(aa)))
                a=radial(S0,c0,d,True);b=radial(W0,c0,d)
                assert a is not None and b is not None and .38<a-b<1.28,(i,Y,aa,a,b)
        e=WV[WV[:,2]<.003,:2];P=cut(WT,.13,2).reshape((-1,2))
        assert len(e)>=4 and abs(WV[:,2].min())<.002 and 10.42<np.ptp(e[:,1])<10.54,(i,len(e),np.ptp(e[:,1]))
        assert len(P)>27 and 4.21<np.ptp(P[:,0])<5.04
        for dx in np.linspace(-10.21,10.23,17):
            for dy in np.linspace(-9.51,9.52,15):
                a,b=col(m,(x+dx,y+dy),38.,49.)
                d,f=col(c,(x+dx,y+dy),39.8,64.0)
                assert a<d<b and f-b>12.8,(i,dx,dy,a,b,d,f)
        contact.extend(P.tolist())
        results.append(dict(caster=i,actual_axle_probes=len(q),radial_rolling_fit_mm=[min(q),max(q)],
            actual_section_at_track_plane_mm=np.ptp(P,axis=0).tolist(),ground_tread_line_width_mm=float(np.ptp(e[:,1])),
            actual_mounting_contact_columns=255))
    V=np.vstack([v for v,T in Q.values()]);dims=np.ptp(V,axis=0)
    # Witness uses a separately built open bed platform. Ground travel has
    # no rails at all. Translate the entire stored V set analytically.
    bed=auth(stage_bed());G0=Columns(bed,37.);bedClear=[];side=.0
    for d in np.linspace(0.,PULL,21):
        for x in np.linspace(-281.76,298.27,17)+d:
            for y in np.linspace(-323.39,323.64,17):
                p=G0.hits((x,y),220.,359.)
                if len(p)>=2:
                    diff=float(p[0]-V[:,2].max());assert diff>55.3
                    bedClear.append(diff)
    assert len(bedClear)>3840
    df=max(abs(V[:,1].min()),abs(V[:,1].max()))
    inner_leg_clear=float(stage_leg(280.,595.)[0][:,1].min()-df)
    assert inner_leg_clear>142.
    assert 668.4<dims[0]<672.9 and 772.8<dims[1]<778.3 and 175.5<dims[2]<176.3,(dims,)
    return dict(world_size_mm=dims.tolist(),true_through_front_finger_recess_low_dimensions_mm=np.min(G,axis=0).tolist(),
      real_hole_radius_checks=forged,clear_hand_aperture_columns=len(th),
      actual_wall_section_mm=[float(min(wall)),float(max(wall))],rear_section_mm=[min(rear),max(rear)],
      real_closed_floor_columns=len(floor_p),actual_solid_floor_thickness_range_mm=[min(floor_p),max(floor_p)],liner_sits_on_genuinely_closed_floor_check_count=len(cavity),caster_fits=results,
      steady_rolling_travel_in_stage_scene_mm=PULL,under_bed_passage_clearance_probe_count=len(bedClear),
      minimum_virtual_platform_clearance_mm=min(bedClear),near_bed_leg_virtual_gap_mm=inner_leg_clear,
      qualification="Digital clearance and geometry only. Bedding and bed parts are props, not the shipped product.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==39
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.12 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,underbed_tray_and_independent_roll_proof=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H267 AUDIT PASS",mode,raw,flush=True)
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






def stage_headboard():
    P=((175.,697.,11.2),(182.,726.,22.3),(202.,746.,32.4),(330.,782.,37.3),(456.,797.,41.3),
       (791.,796.,40.3),(924.,788.,39.1),(979.,772.,36.9),(1004.,736.,29.4),(1009.,701.,19.6))
    return shape(P,(0.,-1457.,0.),176,.319)
def stage_pillow(x):
    P=((632.12,209.,102.8),(632.83,242.,117.7),(640.27,261.,129.8),(657.59,273.,138.3),
       (675.31,269.,134.6),(695.89,251.,123.4),(711.4,224.,102.4),(718.14,178.,85.86),
       (720.2,132.,66.1),(720.25,75.,45.6))
    return shape(P,(x,-1141.,0.),149,.488)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view=="wheel":
        Z=max(float((p.matrix_world@q.co).z) for p in parts for q in p.data.vertices)
        for p in parts:
            p.rotation_euler.x=math.pi;p.location.z=Z+.00016
    if view in ("use","parked"):
        stagewood=woven("Stage only / walnut surrounding frame",(.113,.072,.041),.595,.0,"wood")
        mattress=woven("Stage only / oat and dust linen mattress corner",(.358,.270,.179),.867,.23,"linen")
        sheet1=woven("Stage only / folded moss cardigan or bed linen",(.160,.238,.173),.850,.25,"linen")
        sheet2=woven("Stage only / taupe woven folded guest blanket",(.387,.265,.165),.825,.25,"shirt")
        props.append(obj("Stage only / local bed platform",stage_bed(),[stagewood]))
        props.append(obj("Stage only / mattress section",stage_mat(),[mattress]))
        for i,x in enumerate((-1252.,279.)):
            for j,y in enumerate((-602.,602.)):
                props.append(obj(f"Stage only / bed support {i} {j}",stage_leg(x,y),[stagewood]))
        dx=(PULL*M if view=="use" else 0.)
        for o in parts:o.location.x=dx
        o=obj("Stage only / first folded bedding inside tray",pillow(109.,-190.,True),[sheet1]);o.location.x=dx;props.append(o)
        o=obj("Stage only / second folded bedding inside tray",pillow(105.,169.,False),[sheet2]);o.location.x=dx;props.append(o)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=13.,location=(0.,0.,-.00013))
    stage=bpy.data.materials.new("Stage only / chocolate and dusky plum textured floor")
    stage.diffuse_color=(.018,.014,.019,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.027,.019,.025,1.);p.inputs["Roughness"].default_value=.848
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=844.;b.inputs["Strength"].default_value=.165;b.inputs["Distance"].default_value=.000118
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lamps=(
        ("Soft raking warm wood window",(.70,-.95,1.34),188.,.617,.748,(1.,.936,.850)),
        ("Warm saddle contrast separator",(-.68,.56,1.16),116.,.413,.695,(1.,.876,.752)),
        ("Mild neutral linen bounce",(.70,.58,.63),37.,.445,.364,(.923,.940,1.)),
        ("Localized glaze for the near small wheels",(.58,-.65,.208),16.1,.261,.241,(1.,.927,.886)),
    )
    target=(.153 if view=="use" else 0.,0.,.098)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / subdued walnut ambient return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.445,.390,.418,1.);p.inputs["Strength"].default_value=.102
    d=bpy.data.cameras.new("Fern Hollow / low storage drawer and floor rolls");d.type="ORTHO";d.clip_start=.003;d.clip_end=15.
    o=bpy.data.objects.new("Fern Hollow / low storage drawer and floor rolls",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.03,-.74,.77);aim(o,(0.,0.,.084));framed(o,parts,aspect)
    elif view=="inside":
        o.location=(.39,-.46,1.39);aim(o,(0.,0.,.090));framed(o,parts,aspect)
    elif view=="use":
        o.location=(1.51,-1.142,1.02);aim(o,(-.353,0.,.222));framed(o,parts+props,aspect)
    elif view=="parked":
        o.location=(1.391,-.953,.704);aim(o,(-.358,0.,.217));framed(o,parts+props,aspect)
    elif view=="wheel":
        C=np.asarray((.20,.304,.153));o.location=Vector(tuple(C+(.42,.39,.317)));aim(o,C);d.ortho_scale=.325
    else:
        C=np.asarray((.311,0.,.125));o.location=Vector(tuple(C+(.488,-.218,.23)));aim(o,C);d.ortho_scale=.315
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
    print("H267 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","parked","wheel","inside"),nargs="?")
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
