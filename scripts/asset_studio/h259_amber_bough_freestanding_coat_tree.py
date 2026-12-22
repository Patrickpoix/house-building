"""H259 Amber Bough: floor-standing entryway coat and hat tree.
Original warm oak / copper composition. Product functionality and scale
references only; no vendor design, appearance, performance rating or model copied:
https://www.umbra.com/collections/coat-racks-valets/products/flapper-coat-rack
https://www.zanotta.com/en-us/products/furnishing-accessories/sciangai
Six independent fixed returned pegs in two offset tiers, radial seat shells,
a recessed base mast, a rigid weighted base and four level floor contacts.
Rendered bag, scarf and textile witness loops do not form part of the asset.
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

ASSET="H259";STEM="h259_amber_bough_freestanding_coat_tree";M=.001;TAU=math.tau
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

MATS={
 "oak":("Amber Bough / glazed rich honey solid oak",(.298,.147,.062),.461,.0,"wood"),
 "copper":("Amber Bough / brushed muted copper-bronze",(.348,.188,.093),.36,.0,"brass"),
 "darkmetal":("Amber Bough / burnished warm ingot sockets",(.207,.112,.061),.494,.0,"bronze"),
 "base":("Amber Bough / deep sepia sand-cast iron",(.097,.062,.045),.746,.0,"base"),
 "pad":("Amber Bough / dense burnt cacao nonmarking pad",(.054,.040,.036),.804,.0,"rubber"),
}
TIERS=((1224.,(-123.,-3.,117.),"Low"),(1537.,(-64.,56.,176.),"High"))
FK=(27.,104.,111.90,113.75,169.5,351.,671.,911.,1190.,1247.,1432.,1555.,1645.,1664.,1674.)
FR=(23.58,23.58,23.45,29.87,32.42,36.71,37.96,36.79,34.44,33.99,30.61,28.31,25.19,24.06,22.45)
FANG=(26.,116.,206.,296.)
JY=(4.129,4.916,6.0,14.0,28.0,32.0,34.3,36.9,40.2,44.0,58.,73.,86.,101.,114.,125.,136.,145.,151.,155.,158.6,161.3,163.2,164.0)
JZ=(0.,0.,0.,0.,0.,0.,0.,0.,0.,-.58,-8.6,-15.21,-16.09,-15.87,-12.89,-5.88,9.8,26.65,38.2,45.3,50.4,53.7,55.5,55.93)
JR=(7.28,8.16,8.48,8.50,8.52,8.48,8.56,8.76,9.29,10.64,10.81,10.48,10.42,10.52,10.85,10.71,10.13,9.57,9.25,8.97,8.06,6.73,4.15,1.74)
def loc(a):
    a=np.radians(a);u=np.array((math.cos(a),math.sin(a),0.));return u,np.array((-u[1],u[0],0.))
def rotated(g,a,z):
    # Local positions are signed transverse, vertical, and branch-axis distance.
    u,t=loc(a);v,f,uv=g
    Q=v[:,0,None]*t+v[:,2,None]*u;Q[:,2]=v[:,1]+z
    v,f=data(Q,f);return v,f,uv
def circ(P,N0=96,loop=False,center=(0.,0.,0.),gl=0.):
    a=np.arange(N0)*TAU/N0;V=[];F=[]
    for z,r in P:
        q=float(r)+gl*np.cos(3.*a+.48)*math.sin(float(z)*.046)
        V.extend(stack(q*np.cos(a),q*np.sin(a),z+0.*a))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*N0,((i+1)%len(P))*N0,N0)
    if not loop:F.extend((tuple(range(N0)),tuple(range(len(V)-1,len(V)-1-N0,-1))))
    v,f=data(np.asarray(V)+np.asarray(center),F)
    return v,f,stack(np.tile(a/TAU,len(P)),(v[:,2]+.23*np.hypot(v[:,0],v[:,1]))/145.)
def profile(z):return cubic(z,FK,FR)
def collar_rad(z):return float(profile(z))+14.72
def flute(z,a):
    # Localized shallow six paired finger flutes, smoothly fading into the turnings.
    start=S((z-218.)/198.)*(1.-S((z-915.)/234.))
    accent=.43*S((z-1284.)/36.)*(1.-S((z-1405.)/76.))
    return 2.08*(start+accent)*(.5+.5*np.cos(12.*a))**10.
def pole():
    n=168;a=np.arange(n)*TAU/n
    zs=np.unique(np.r_[FK,np.linspace(120.,1662.,220),111.2,112.2,113.08,115.6,118.3,
         1674.64,1675.11,1676.08,1677.2,1678.4,1679.2,1680.3,1681.13,1681.9])
    V=[];F=[]
    zzs=(1674.0,1674.64,1675.11,1676.08,1677.2,1678.4,1679.2,1680.3,1681.13,1681.9)
    nr=(22.45,21.93,21.10,19.73,17.62,14.52,11.47,8.41,4.82,1.48)
    for z in zs:
        r=(profile(z) if z<=1674. else cubic(z,zzs,nr))-flute(z,a)
        V.extend(stack(r*np.cos(a),r*np.sin(a),z+0.*a))
    for i in range(len(zs)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(V,F)
    return v,f,stack(np.tile(a/TAU,len(zs)),v[:,2]/187.)
def hub():
    # Deep true blind socket; the open mouth continues through the ferrule above.
    p=((24.22,18.00),(24.22,23.13),(24.82,24.16),(25.79,24.30),(29.52,24.18),
       (33.74,24.18),(39.28,24.18),(41.36,24.26),(42.37,24.82),(43.02,26.27),
       (43.19,31.50),(42.91,40.23),(42.52,53.18),(41.66,74.23),(40.86,100.3),
       (40.22,141.6),(38.25,213.2),(36.80,253.6),(35.09,284.50),(33.37,300.71),
       (31.22,305.13),(28.11,307.1),(24.9,307.58),(20.,307.70),(12.97,306.51),
       (9.89,304.61),(8.22,301.52),(7.15,294.96),(6.38,281.36),
       (6.05,235.1),(6.05,197.81),(6.21,67.41),(6.58,18.31))
    return circ(p,168)
def ferrule():
    return circ(((41.165,24.82),(43.06,24.66),(47.9,24.43),(58.9,24.36),
      (74.4,24.35),(91.2,24.37),(105.22,24.35),(108.93,24.80),
      (111.64,25.51),(112.16,26.59),(112.25,28.15),(111.9,30.09),
      (110.8,32.01),(108.8,34.08),(105.22,34.84),(100.32,35.02),
      (66.32,36.39),(50.93,37.95),(45.60,39.62),(43.2,41.30),
      (41.9,41.68),(41.165,40.41)),136,True)
def foot(a):
    u,t=loc(a);b=u*227.
    return circ(((0.,11.2),(0.,16.82),(.048,20.93),(.40,24.71),(1.19,26.39),(2.02,27.02),
        (4.79,26.22),(5.6,24.27),(6.065,23.33),(6.075,20.92)),68,False,b)
def neck(z):
    def inner(d,clear):return (z+d,float(profile(z+d))+clear)
    i=[inner(*q) for q in ((-17.6,1.30),(-16.21,.811),(-13.62,.63),(-10.27,.57),(-5.,.536),
         (0.,.535),(5.,.531),(10.27,.58),(13.62,.681),(16.21,.842),(17.6,1.30))]
    R=collar_rad(z)
    o=[(z+t,R+r) for t,r in ((17.8,-11.9),(17.72,-7.88),(17.48,-4.25),
       (16.82,-2.21),(15.78,-1.02),(12.93,-.33),(9.72,-.14),(.0,.0),
       (-9.72,-.14),(-12.93,-.33),(-15.78,-1.02),(-16.82,-2.21),(-17.48,-4.25),
       (-17.72,-7.88),(-17.8,-11.9))]
    return circ(i+o,136,True)
def socket(z,a):
    R=collar_rad(z)
    # Both end closures are real; plug entry at d=37 is genuinely open.
    v=((3.22,5.),(3.22,7.76),(3.76,8.44),(4.52,8.91),(6.50,8.92),(12.2,8.90),
       (21.2,8.93),(30.9,8.941),(34.96,8.981),(36.42,9.39),(37.43,10.25),
       (37.58,11.31),(37.51,12.45),(36.17,14.03),(34.05,15.41),(29.66,15.98),
       (21.58,15.92),(13.22,16.54),(6.42,17.34),(3.23,17.91),(-.12,18.03),
       (-1.43,17.38),(-1.73,16.13),(-1.76,12.83),(-1.76,6.08))
    return rotated(circ([(d+R,r) for d,r in v],96),a,z)
def arc(d,h):
    d0=np.asarray(d)
    return (np.where(d0<44.,d0,44.+(d0-44.)*(1. if h else .765)),
            cubic(d0,JY,JZ)*(1. if h else .815))
def hook(z,a,high):
    R=collar_rad(z)
    w=np.unique(np.r_[JY,np.linspace(4.203,163.89,160)])
    d,j=arc(w,high);rv=np.where(w<43.,np.interp(w,JY,JR),cubic(w,JY,JR))
    P=stack(0.*d,j,d+R);T=unit(np.gradient(P,axis=0))
    B=unit(np.cross(T,np.array((1.,0.,0.))))
    ang=np.arange(72)*TAU/72.
    V=P[:,None,:]+rv[:,None,None]*(np.sin(ang)[None,:,None]*B[:,None,:]+np.cos(ang)[None,:,None]*np.array((1.,0.,0.)))
    F=[]
    for t in range(len(P)-1):F+=rows(t*len(ang),(t+1)*len(ang),len(ang))
    F.extend((tuple(range(len(ang))),tuple(range(V.size//3-1,V.size//3-1-len(ang),-1))))
    v,f=data(V.reshape((-1,3)),F)
    return rotated((v,f,stack(np.tile(ang/TAU,len(w)), np.repeat((d+R)/155.,len(ang)))),a,z)
def tag(z,a):
    # Thin bronze reveal line cut below the crown, not cosmetic fasteners.
    return rotated(circ(((33.54+collar_rad(z),15.48),(34.88+collar_rad(z),15.48),
        (35.23+collar_rad(z),14.51),(35.24+collar_rad(z),14.0),(34.61+collar_rad(z),14.43),
        (33.98+collar_rad(z),15.23),(33.50+collar_rad(z),15.38)),82,True),a,z)
def design():
    yield "Oak_full_turning_integral_low_tenon","oak",pole(),None
    yield "Solid_weighted_cast_base_true_blind_socket","base",hub(),None
    yield "Turned_bored_bronze_base_ferrule","copper",ferrule(),None
    for i,a in enumerate(FANG,1):yield f"Floor_round_pad_{i:02}","pad",foot(a),None
    for z,az,t in TIERS:
        yield f"{t}_through_bored_crown_band","darkmetal",neck(z),None
        for k,a in enumerate(az,1):
            yield f"{t}_{k:02}_separate_blind_socket","darkmetal",socket(z,a),None
            yield f"{t}_{k:02}_bronze_return_hook","copper",hook(z,a,t=="High"),None
            yield f"{t}_{k:02}_machined_socket_reveal","copper",tag(z,a),None

def sweep_ribbon(P,width,thick,n=40):
    # Closed soft textile cross sections with a local longitudinal material basis.
    P=np.asarray(P);T=unit(np.gradient(P,axis=0));a=np.arange(n)*TAU/n
    B=unit(np.cross(T,(0.,0.,1.)));V=unit(np.cross(B,T));L=np.sign(np.cos(a))*abs(np.cos(a))**.72
    Q=np.sign(np.sin(a))*abs(np.sin(a))**.72
    R=P[:,None,:]+np.broadcast_to(width,(len(P),))[:,None,None]*V[:,None,:]*L[None,:,None]
    R+=np.broadcast_to(thick,(len(P),))[:,None,None]*B[:,None,:]*Q[None,:,None]
    F=[]
    for i in range(len(P)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(R.size//3-1,R.size//3-1-n,-1))))
    v,f=data(R.reshape((-1,3)),F)
    uv=stack(np.tile((L+1.)*.5,len(P)),
        np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/129.,n))
    return v,f,uv
def link_section(high):
    d,z0=arc(86.,high)
    return float(d),float(z0),float(cubic(86.,JY,JR))
def stage_strap(z,a,high=False):
    r,zc,H=link_section(high);D=collar_rad(z)+r
    W=H+1.75 if not high else H+1.64
    t=np.linspace(np.pi,0.,89)
    mid=stack(W*np.cos(t),zc+W*np.sin(t),D+0.*t)
    k=np.linspace(0.,1.,78)[1:];end=[];sw=[]
    for sg in (-1.,1.):
        if high:
            B=stack(sg*(W+38.*S(k)+12.*k**2)+7.1*np.sin(k*3.)**2,
                zc-k*(390. if sg<0 else 476.)-4.*np.sin(np.pi*k),
                D+59.*S(k)+10.*np.sin(k*4.7)**2+.3*sg*k)
            scale=4.7+29.*S((k-.09)/.54)+1.53*np.sin(k*7.)
        else:
            B=stack(sg*(W+95.*S(k)+2.8*k**2),zc-284.6*k,D+25.6*S(k)+12.3*S((k-.835)/.165))
            scale=4.8+6.7*S((k-.04)/.64)
        end.append(B);sw.append(scale)
    P=np.vstack((end[0][::-1],mid,end[1]));V=np.r_[sw[0][::-1],np.ones(len(t))*4.7,sw[1]]
    A=abs(np.linspace(-1.,1.,len(P)))
    width=V*(.89+.11*S((1.-A)/.03))
    thick=np.where(A>.985,.71,1.20 if not high else 1.15)
    return rotated(sweep_ribbon(P,width,thick),a,z)
def bag_cart(z,a):
    r,zc,_=link_section(False);D=collar_rad(z)+r+24.7+26.4
    n=164;b=np.arange(n)*TAU/n
    q=np.sign(np.cos(b))*abs(np.cos(b))**.88;c=np.sign(np.sin(b))*abs(np.sin(b))**.83
    def ring(h,x,y,l):
        t=.61*np.sin(6.*b+.4)+.56*np.sin(9.*b-.93)
        return stack(q*(x+.87*t*l),zc+h+l*(.63*np.sin(b*7.2)+.75*np.cos(b*4.))+0.*b,
             D+c*(y+t*l)+1.21*l*np.sin(7.*b))
    outer=((-535.,101.,28.,.2),(-534.,109.,34.,.4),(-529.,113.,38.5,1.),(-513.,115.,40.5,1.4),
        (-475.,118.,43.2,1.65),(-440.,122.,44.2,1.76),(-394.,124.,42.8,1.87),
        (-354.,124.4,39.9,1.56),(-315.,124.6,34.9,1.45),(-283.,126.,27.8,1.2),
        (-275.,124.4,27.0,1.1),(-272.95,122.2,25.56,1.02))
    inner=((-272.89,120.18,24.17,1.01),(-274.7,120.5,22.98,1.06),(-283.7,121.88,24.87,1.18),
       (-315.1,121.8,32.,1.44),(-354.12,121.58,37.1,1.55),(-394.06,121.12,39.88,1.86),
       (-440.,119.08,41.23,1.76),(-475.,115.18,40.29,1.63),
       (-512.42,112.31,37.71,1.38),(-528.07,109.34,35.4,.92),(-530.6,102.9,28.3,.26))
    A=[];F=[]
    for d in outer+inner:A.extend(ring(*d))
    for j in range(len(outer+inner)-1):F+=rows(j*n,(j+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(A)-1,len(A)-1-n,-1))))
    v,f=data(A,F);g=v,f,stack(np.tile(b/TAU,len(outer+inner)),(v[:,1]+551.)/112.)
    return rotated(g,a,z)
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
    if k in ("cedar","wood"):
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
    u=a.uv_layers.new(name="Amber Bough / longitudinal oak fibres, turned sockets, and cast iron UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Freestanding original solid oak coat tree / six fixed returned hooks / no staging actors."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.endswith("_bronze_return_hook"):
            o["construction"]="Fixed formed and finished return, with integral mounting stem seated in matching blind socket."
        if "true_blind_socket" in name or "bored" in name:
            o["construction"]="True axial seat oriented to matching mast, true solid floor at weighted base."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H259 BUILD COMPLETE",out,flush=True)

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
def convex(x):
    q=sorted(set(map(tuple,np.round(x,4))));S0=[]
    for a in q:
        while len(S0)>1 and cross2(np.subtract(S0[-1],S0[-2]),np.subtract(a,S0[-1]))<=0.:S0.pop()
        S0.append(a)
    S1=[]
    for a in reversed(q):
        while len(S1)>1 and cross2(np.subtract(S1[-1],S1[-2]),np.subtract(a,S1[-1]))<=0.:S1.pop()
        S1.append(a)
    return np.asarray(S0[:-1]+S1[:-1])
def hull_gap(H,p):
    e=np.roll(H,-1,axis=0)-H
    return float((cross2(e,(np.asarray(p)[None,:]-H))/np.linalg.norm(e,axis=1)).min())
def authored_tri(g):
    v=np.asarray(g[0]*M,dtype=np.float32).astype(float)*1000.
    return triangles(v,g[1])
def proof(Q):
    mast,MT=Q["Oak_full_turning_integral_low_tenon"];B,BT=Q["Solid_weighted_cast_base_true_blind_socket"]
    ferrule,FT=Q["Turned_bored_bronze_base_ferrule"]
    measurements=[]
    for z in np.linspace(28.13,41.15,18):
        measurements+=gaps(cut(BT,z,2),cut(MT,z,2),np.array((0.,0.)),84,.36,1.61,"true base blind socket",z)
    for z in np.linspace(47.08,112.147,31):
        measurements+=gaps(cut(FT,z,2),cut(MT,z,2),np.array((0.,0.)),84,.47,3.7,"bored base ferrule true inlet",z)
    assert abs(float(mast[:,2].min())-27.)<.004 and len(cut(BT,25.1,2))>70
    base_gap=float(mast[:,2].min()-24.22);assert 2.7<base_gap<2.9
    rim=np.vstack([cut(BT,t,2).reshape((-1,2)) for t in [19.8,23.1,26.9,29.1]])
    assert max(np.linalg.norm(rim,axis=1))>306.5
    allfeet=[];pads=[]
    for i,a in enumerate(FANG,1):
        v,T=Q[f"Floor_round_pad_{i:02}"];u,_=loc(a);c=u[:2]*227.
        p=v[v[:,2]<.02,:2]
        assert len(p)>=68 and abs(float(v[:,2].min()))<.003
        d=np.linalg.norm(p-c,axis=1);area=abs(cross2(convex(p),np.roll(convex(p),1,axis=0)).sum()*.5)
        assert d.max()>16.8 and 850.<area<960.,(i,d.max(),area)
        bv=B[np.linalg.norm(B[:,:2]-c,axis=1)<40.]
        # The cast underside is flat in the pad contact band: the pad top must reach it.
        assert abs(float(v[:,2].max())-float(bv[:,2].min()))<.03,(i,v[:,2].max(),bv[:,2].min())
        allfeet.extend(p);pads.append(dict(neutral_pad_contact_area_mm2=float(area),actual_pad_center_MM=c.tolist()))
    h=convex(allfeet)
    footmargin=hull_gap(h,(0.,0.));assert 171.<footmargin<187.
    tiers=[];hdata=[]
    for z,az,t in TIERS:
        V,C=Q[f"{t}_through_bored_crown_band"];g1=[]
        for d in np.linspace(-16.991,16.98,19):
            g1+=gaps(cut(C,z+d,2),cut(MT,z+d,2),np.array((0.,0.)),84,.37,1.63,
               "crown band on actual taper",(t,float(d)))
        tiers.append(dict(tier=t,seat_clearance_range_mm=[min(g1),max(g1)],actual_probe_count=len(g1)))
        for k,a in enumerate(az,1):
            n=f"{t}_{k:02}";HV,HT=Q[n+"_bronze_return_hook"];_,ST=Q[n+"_separate_blind_socket"]
            r=collar_rad(z)
            X=local(HT,z,a);Y=local(ST,z,a);P=local(HV,z,a)
            m=[];tested=0
            for d in np.linspace(5.443,37.12,25):
                A=cut(Y,r+d,2);H=cut(X,r+d,2)
                m+=gaps(A,H,np.array((0.,0.)),82,.298,1.65,"actual blind receptacle plug", (n,float(d)))
                assert not segment_cross(A,H),(n,d,"hardware sections crossed")
                tested+=1
            first=float(P[:,2].min()-r);deep=37.38-first
            assert 32.98<deep<33.50 and abs(first-4.129)<.007
            # Socket's raw far-end cap does not establish bore depth. Examine
            # opening and closing near the actual buried bore floor via sections.
            assert len(line(cut(Y,r+2.97,2),0.))==2,(n,"blind floor")
            assert len(line(cut(Y,r+5.43,2),.07))==4,(n,"open bore before inset stem")
            # The solid back spigot penetrates the shell of the external collar,
            # not the oak or the bore. Both interfaces are measured on stored meshes.
            U,T0=loc(a)
            C0=cut(C,z+.019,2);Sback=cut(Y,.019,1);seat_gaps=[]
            for t0 in np.linspace(-9.8,9.8,17):
                back=line(Sback,t0+.017)
                assert len(back)>=2,(n,t0,"missing fully formed spigot face")
                a0=math.atan2(t0+.017,float(back[0]));direction=U[:2]*math.cos(a0)+T0[:2]*math.sin(a0)
                inner=radial(C0,np.zeros(2),direction);outer=radial(C0,np.zeros(2),direction,True)
                front=float(np.hypot(t0+.017,back[0]));seat_gaps.append(outer-front)
                assert inner is not None and outer is not None and .55<outer-front<2.12 and front-inner>10.,(n,t0,inner,outer,front)
            R,S0,_=link_section(t=="High")
            HX=cut(X,r+R,2);J=line(HX,.0931)
            assert len(J)==2 and 19.<J[-1]-J[0]<22.
            E=float(P[:,2].max());Jtip=line(cut(X,E-2.9,2),.0531)
            assert len(Jtip)==2 and np.mean(Jtip)-np.mean(J)>48.,(n,Jtip,J)
            pos=U[:2]*(r+R)
            contact=hull_gap(h,pos);assert contact>28.,(n,contact)
            # Independent reference strap routed around each real peg surface.
            AJ=local(authored_tri(stage_strap(z,a,t=="High")),z,a)
            gap=[];sections=0
            for pp in np.linspace(-3.81,3.81,13):
                A=cut(X,r+R+pp,2);K=cut(AJ,r+R+pp,2)
                assert len(A)>50 and len(K)>25 and not segment_cross(A,K),(n,pp)
                p=line(A,.1961);q=line(K,.1961)
                assert len(p)==2 and len(q)==2 and .07<q[0]-p[-1]<2.4,(n,pp,p,q)
                gap.append(q[0]-p[-1]);sections+=1
            hdata.append(dict(peg=n,blind_socket_plug_axial_seat_mm=deep,
                mount_radial_clearance_mm=[min(m),max(m)],socket_mount_probes=len(m),
                socket_base_coverage_inside_band_mm=[min(seat_gaps),max(seat_gaps)],socket_base_contact_column_count=len(seat_gaps),
                actual_nonintersecting_fit_sections=tested,turned_tip_rise_from_saddle_mm=float(np.mean(Jtip)-np.mean(J)),
                measured_stage_strap_inner_clearance_mm=[min(gap),max(gap)],stage_strap_sections=sections,
                plan_saddle_inside_pad_hull_clearance_mm=contact,
                radial_support_depth_from_mast_axis_mm=float(np.linalg.norm(pos))))
    # The showcase tote is not a hovering prop: both folded strap ends
    # physically meet the front cloth shell in every sampled seam section.
    bZ,bA,_=TIERS[0];az=bA[0];_,bD,bR=link_section(False)
    bag=local(authored_tri(bag_cart(bZ,az)),bZ,az)
    tape=local(authored_tri(stage_strap(bZ,az,False)),bZ,az);stitched=0
    for h0 in (-273.99,-277.02,-280.07,-282.51,-283.67,-284.08):
        A=cut(bag,bD+h0,1);T=cut(tape,bD+h0,1);k=-h0/284.6
        for sg in (-1.,1.):
            p=(bR+1.75+95.*S(k)+2.8*k*k)*sg
            shell=line(A,p);binding=line(T,p)
            assert len(shell)==4 and len(binding)==2 and binding[0]<shell[0]<shell[1]<binding[-1]<shell[2]
            assert segment_cross(A,T[T.mean(axis=1)[:,0]*sg>0.])
            stitched+=1
    allv=np.vstack([v for v,T in Q.values()]);size=np.ptp(allv,axis=0)
    assert 1679.<size[2]<1685. and 613.<size[0]<617. and 613.<size[1]<617.
    return dict(world_bounds_mm=size.tolist(),weighted_base_blind_bore_and_ferrule_fit_radial_gap_range_mm=[min(measurements),max(measurements)],
       mast_seat_clearance_probes=len(measurements),mast_tenon_under_inner_base_lip_mm=float(42.37-mast[:,2].min()),
       real_mast_tenon_over_bore_floor_mm=base_gap,four_floor_pad_support_geometry=pads,
       center_inradius_to_contact_hull_mm=footmargin,neck_fits=tiers,six_hooks=hdata,
       optional_stage_tote_stitched_anchor_sections=stitched,
       witness_note="The strap and bag are render only. Plan projection is a placement witness, not a weight/stability/performance rating.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==27
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>35. and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,coat_tree_cap_and_peg_fit=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H259 AUDIT PASS",mode,raw,flush=True)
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





def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view=="use":
        z,aa,t=TIERS[0];j,bb,u=TIERS[1]
        bag=woven("Stage only / warm petrol cotton twill",(.085,.173,.160),.848,.25,"shirt")
        loops=woven("Stage only / deep Loden shoulder tape",(.107,.195,.167),.814,.29,"linen")
        scarf=woven("Stage only / muted roasted copper silk scarf",(.319,.099,.053),.516,.48,"silk")
        props.append(obj("Stage only / soft canvas tote bag",bag_cart(z,aa[0]),[bag]))
        props.append(obj("Stage only / fitted bag carry strap",stage_strap(z,aa[0]),[loops]))
        props.append(obj("Stage only / bronze-madder scarf on upper return",stage_strap(j,bb[0],True),[scarf]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=15.,location=(0.,0.,-.00016))
    stage=bpy.data.materials.new("Stage only / earthy aubergine showroom floor")
    stage.diffuse_color=(.028,.018,.021,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.035,.022,.029,1.);p.inputs["Roughness"].default_value=.896
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=756.;b.inputs["Strength"].default_value=.128;b.inputs["Distance"].default_value=.000166
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    cy=-2.5 if view=="back" else 2.5
    bpy.ops.mesh.primitive_plane_add(size=15.,location=(0.,cy,1.32),rotation=((-.5 if view=="back" else .5)*math.pi,0.,0.))
    bpy.context.object.data.materials.append(stage)
    lights=(
        ("Wide warm raking front window",(-1.42,-1.51,2.62),417.,.59,1.36,(1.,.946,.886)),
        ("Clear amber separation rim",(.92,.59,2.37),304.,.49,1.11,(1.,.897,.756)),
        ("Narrow tempered beige fill",(.68,-1.92,1.43),96.,.59,.99,(.947,.955,1.)),
        ("Concealed low warm cast iron fill",(-.49,-.48,.52),66.,.45,.580,(1.,.941,.863)),
    )
    target=(0.,0.,.425 if view=="base" else 1.332 if view in ("detail","hook") else .901)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="back" else y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / dim dusty warm return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.448,.387,.413,1.);p.inputs["Strength"].default_value=.134
    d=bpy.data.cameras.new("Amber Bough / coat tree and bronze collar camera");d.type="ORTHO";d.clip_start=.005;d.clip_end=20.
    o=bpy.data.objects.new("Amber Bough / coat tree and bronze collar camera",d);s.collection.objects.link(o);s.camera=o
    tall=view in ("hero","use","back")
    aspect=(size/(3*size//4) if tall else (3*size//4)/size)
    if view=="hero":
        o.location=(.982,-4.121,1.99);aim(o,(0.,0.,.824));framed(o,parts,aspect)
    elif view=="back":
        o.location=(-2.49,3.46,1.94);aim(o,(0.,0.,.847));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.288,-4.041,1.74);aim(o,(0.,0.,.821));framed(o,parts+props,aspect)
    elif view=="base":
        C=np.asarray((0.,0.,.096));o.location=Vector(tuple(C+(.72,-1.30,.927)));aim(o,C);d.ortho_scale=.830
    elif view=="hook":
        C=np.asarray((.044,-.095,1.563));o.location=Vector(tuple(C+(.45,-.32,.234)));aim(o,C);d.ortho_scale=.367
    else:
        C=np.asarray((-.012,.0,1.449));o.location=Vector(tuple(C+(.67,-1.77,.612)));aim(o,C);d.ortho_scale=.763
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.47
    s.render.resolution_x=3*size//4 if tall else size;s.render.resolution_y=size if tall else 3*size//4
    s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H259 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","base","hook","back"),nargs="?")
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
