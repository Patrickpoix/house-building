"""H265 Alder Span: original two-floor-side rolling bridge table for bed use.
Functional references only, not the referenced vendor designs or claims:
https://tribesigns.com/collections/overbed-table/products/tribesigns-mobile-adjustable-overbed-table-with-charging-station
https://manufacturer.gastac.com/gb/product/over-bed-desk/
Soft-grained oak deck, twin telescoping upright pairs, four independently
bored rolling casters and detachable stage bedding. No rating, universal bed
fit, clinical, ergonomics or structural safety claims. Stage not in exports.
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

ASSET="H265";STEM="h265_alder_span_rolling_overbed_bridge_table";M=.001;TAU=math.tau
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





RISE=96.;SIDE=846.;WTOP=922.;ZAX=26.35;END=223.
SPA=(("Left",-SIDE),("Right",SIDE));ROWS=(("Front",-END),("Rear",END))
MATS={
 "wood":("Alder Span / smoked honey white oak through deck and edge",(.361,.218,.108),.482,.0,"wood"),
 "steel":("Alder Span / cream taupe finely textured powdercoat",(.282,.221,.170),.621,.0,"stone"),
 "inner":("Alder Span / open-pore warm dark anodized slide metal",(.294,.213,.148),.409,.0,"bronze"),
 "trim":("Alder Span / gently burnished warm bronze retainers",(.338,.176,.093),.404,.0,"brass"),
 "dark":("Alder Span / warm coffee glide and compliant guard",(.099,.075,.060),.713,.0,"base"),
 "wheel":("Alder Span / cacao soft rolling polyurethane treads",(.066,.052,.043),.725,.0,"rubber"),
 "brake":("Alder Span / warm tobacco moulded brake keys",(.210,.112,.076),.552,.0,"tpe"),
}
def shape(P,C=(0.,0.,0.),n=140,e=.365,loop=False,axis=2,skew=None,uvmode=None):
    a=np.arange(n)*TAU/n;x=np.sign(np.cos(a))*abs(np.cos(a))**e;y=np.sign(np.sin(a))*abs(np.sin(a))**e
    V=[];F=[]
    for z,w,h in P:
        p=x*w;q=y*h
        if skew is not None:p,q=skew(p,q,z)
        if axis==2:V.extend(stack(p,q,z+0.*a))
        elif axis==1:V.extend(stack(p,z+0.*a,q))
        else:V.extend(stack(z+0.*a,p,q))
    for j in range(len(P) if loop else len(P)-1):F+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(np.asarray(V)+np.asarray(C),F)
    if uvmode=="oak":uv=stack((v[:,1]+237.)/474.,(v[:,0]+907.)/1284.)
    else:uv=stack(np.tile(a/TAU,len(P)),(v[:,axis]+.161*(v[:,1]+v[:,2]))/174.)
    return v,f,uv
def desk():
    P=((887.31,857.21,177.31),(887.36,875.31,194.93),(887.74,889.56,209.66),
       (888.63,895.86,214.91),(890.57,901.03,220.83),(893.89,904.38,223.72),
       (900.28,906.22,225.34),(910.64,906.42,225.64),(915.79,905.44,225.18),
       (918.53,903.54,223.81),(920.20,901.19,221.58),(921.24,896.70,216.64),
       (921.88,889.11,208.20),(922.,877.53,195.59),(922.,850.22,168.51),(922.,819.72,144.62))
    def s(x,y,z):
        u=abs(x)/907.
        g=7.3*S((.91-u)/.21)
        y=y-g*S((-y-72.)/143.)+.65*np.cos(x*.0053)*S((y+142.)/300.)
        return x,y
    return shape(P,n=284,e=.249,skew=s,uvmode="oak")
def framebeam():
    P=((-848.43,15.6,9.2),(-846.4,24.46,13.12),(-841.01,31.38,15.98),(-822.46,35.12,16.27),
       (-795.42,36.24,16.97),(-709.16,37.61,17.91),(-602.33,37.83,18.51),
       (-389.95,37.96,18.82),(0.,37.99,18.96),(389.95,37.96,18.82),(602.33,37.83,18.51),
       (709.16,37.61,17.91),(795.42,36.24,16.97),(822.46,35.12,16.27),(841.01,31.38,15.98),
       (846.4,24.46,13.12),(848.43,15.6,9.2))
    return shape(P,(0.,5.5,874.1),128,.348,False,0)
def runner(x):
    P=((-264.52,9.35,4.0),(-263.14,20.22,10.20),(-259.23,26.26,13.61),(-253.51,29.21,15.67),
       (-238.12,30.71,17.53),(-210.59,31.64,18.88),(-163.27,32.08,19.93),(-93.48,32.83,21.84),
       (0.,33.69,22.91),(93.48,32.83,21.84),(163.27,32.08,19.93),(210.59,31.64,18.88),
       (238.12,30.71,17.53),(253.51,29.21,15.67),(259.23,26.26,13.61),(263.14,20.22,10.20),
       (264.52,9.35,4.0))
    return shape(P,(x,0.,92.52),156,.421,False,1)
def lower(x):
    P=((106.74,23.12,16.42),(107.09,28.27,21.81),(108.86,30.92,24.84),
       (112.39,31.77,25.85),(120.71,31.36,25.37),(141.26,29.44,23.56),
       (206.62,28.21,22.87),(384.54,28.13,22.86),(534.11,28.14,22.85),
       (619.51,28.18,22.91),(638.34,28.13,22.83),(642.11,27.87,22.54),
       (643.61,27.16,21.97),(644.19,25.98,20.72),(644.35,23.73,18.61),
       (643.58,23.09,18.02),(641.17,22.89,17.86),(636.93,22.82,17.81),
       (613.44,22.80,17.79),(554.41,22.79,17.78),(478.02,22.78,17.79),
       (419.99,22.83,17.80),(351.47,22.85,17.81),(274.79,22.89,17.84),
       (205.67,22.86,17.83),(151.38,22.63,17.64),(127.12,21.14,16.09),
       (123.18,19.28,14.99),(122.30,12.16,9.52))
    return shape(P,(x,0.,0.),156,.365)
def collar(x):
    P=((630.7,28.47,23.11),(635.31,28.40,23.04),(641.12,28.15,22.98),
       (643.25,27.79,22.61),(644.67,26.98,21.88),(645.23,23.42,18.38),
       (645.88,22.69,17.63),(647.46,22.67,17.57),(650.65,22.72,17.63),(652.19,22.96,17.82),
       (652.53,23.76,18.72),(652.58,25.71,20.70),(652.17,28.11,23.68),
       (650.67,29.34,24.62),(646.28,29.58,24.87),(638.13,29.63,24.89),
       (632.37,29.38,24.75),(630.7,28.02,22.89))
    return shape(P,(x,0.,0.),140,.367,True)
def inner(x):
    P=((441.61,19.71,14.69),(441.79,20.74,15.83),(442.93,21.30,16.38),
       (445.45,21.46,16.51),(456.84,21.49,16.53),(504.1,21.51,16.55),
       (590.9,21.52,16.52),(673.08,21.53,16.53),(747.83,21.55,16.54),
       (835.91,21.55,16.55),(867.11,21.55,16.54),(881.85,21.59,16.53),
       (887.21,21.66,16.52),(890.01,21.36,16.13))
    return shape(P,(x,0.,0.),156,.365)
def boot(x):
    P=((110.34,28.79,22.04),(111.61,29.63,23.01),(114.12,29.83,23.52),
       (117.54,29.59,23.47),(120.23,29.31,23.12),(120.73,28.48,22.31),
       (119.54,27.85,22.04),(117.73,28.03,22.20),(114.86,28.11,22.28),(112.10,27.98,22.12))
    return shape([(z,w+2.71,h+2.59) for z,w,h in P],(x,0.,0.),125,.368,True)
def topseat(x):
    P=((868.17,17.71,14.23),(870.82,22.65,17.38),(875.69,26.2,22.92),(880.34,34.53,30.89),
       (885.43,44.61,39.23),(888.43,47.18,43.89),(889.81,45.77,43.42),
       (889.86,29.25,26.38),(889.78,14.16,15.52))
    return shape(P,(x,4.07,0.),132,.289)
def setbutton(x,sign):
    P=((-34.,4.3,4.3),(-33.31,7.91,7.91),(-30.84,9.23,9.23),(-28.37,9.29,9.29),
       (-26.59,8.71,8.71),(-24.88,7.74,7.74),(-18.24,6.94,6.94),(-15.49,5.72,5.72))
    return shape(P,(x,0.,640.7),90,1.0,False,1)
def trimdisc(x,y,z,radius):
    P=((-1.72,.54*radius,.54*radius),(-1.55,.85*radius,.85*radius),
       (-.68,radius,radius),(0.,radius,radius),(.55,.81*radius,.81*radius),(.64,.39*radius,.39*radius))
    return shape(P,(x,y,z),85,1.0,False,2)
def cast_tire(x,y):
    P=((-10.48,17.71,17.71),(-10.84,21.48,21.48),(-10.79,22.89,22.89),
       (-10.63,23.89,23.89),(-10.31,24.68,24.68),(-9.29,25.72,25.72),
       (-7.67,26.22,26.22),(-5.61,26.35,26.35),(0.,26.35,26.35),(5.61,26.35,26.35),
       (7.67,26.22,26.22),(9.29,25.72,25.72),(10.31,24.68,24.68),(10.63,23.89,23.89),
       (10.79,22.89,22.89),(10.84,21.48,21.48),(10.48,17.71,17.71),(9.99,17.24,17.24),
       (5.91,17.09,17.09),(0.,17.06,17.06),(-5.91,17.09,17.09),(-9.99,17.24,17.24))
    return shape(P,(x,y,ZAX),132,1.,True,0)
def cast_hub(x,y):
    Q=((-11.05,5.44),(-10.71,5.35),(-9.9,5.31),(-6.87,5.27),(0.,5.27),
       (6.87,5.27),(9.9,5.31),(10.71,5.35),(11.05,5.44),(11.17,7.60),(11.14,9.32),
       (10.84,11.47),(10.55,14.46),(10.14,17.91),(9.71,18.25),(8.02,18.28),
       (6.31,17.95),(.0,17.79),(-6.31,17.95),(-8.02,18.28),(-9.71,18.25),(-10.14,17.91),
       (-10.55,14.46),(-10.84,11.47),(-11.14,9.32),(-11.17,7.60))
    return shape([(a,r,r) for a,r in Q],(x,y,ZAX),126,1.,True,0)
def cast_ear(x,y,sg):
    v=((11.51,5.43),(11.71,5.30),(12.44,5.22),(13.74,5.23),(15.34,5.24),(16.14,5.30),
       (16.51,5.46),(16.59,7.91),(16.45,9.67),(15.69,10.42),(14.22,10.77),
       (12.55,10.64),(11.77,10.1),(11.48,9.11),(11.45,7.26))
    C=[(a*sg,r,r) for a,r in v]
    return shape(C,(x,y,ZAX),108,1.,True,0)
def cast_axle(x,y):
    v=((-17.83,4.91),(-17.69,6.18),(-17.43,6.71),(-16.95,6.82),(-16.62,5.21),
       (-16.11,4.99),(-12.17,4.94),(-6.02,4.94),(0.,4.96),(6.02,4.94),(12.17,4.94),
       (16.11,4.99),(16.62,5.21),(16.95,6.82),(17.43,6.71),(17.69,6.18),(17.83,4.91))
    return shape([(a,r,r) for a,r in v],(x,y,ZAX),116,1.,False,0)
def fork_arm(x,cy,sg):
    P=((33.51,1.25,2.41),(34.53,2.29,4.99),(36.86,3.12,7.47),(41.51,3.41,8.06),
       (47.35,3.43,8.51),(53.01,3.43,8.98),(58.22,3.71,9.45),(61.79,3.94,9.71),
       (64.50,3.62,8.93),(65.48,2.36,7.98))
    def sl(u,v,z):return u+(1.76*S((z-39.)/23.))*sg,v-8.85*S((z-32.2)/28.5)
    return shape(P,(x+sg*13.21,cy+9.4,0.),99,.57,False,2,sl)
def swivel(x,y):
    P=((62.92,13.2,13.2),(63.35,17.09,17.09),(65.22,20.07,20.07),(67.79,21.21,21.21),
       (70.18,21.57,21.57),(72.18,19.87,19.87),(74.49,16.82,16.82),(76.42,16.65,16.65),
       (77.25,14.91,14.91),(78.11,12.21,12.21),(79.67,9.84,9.84),(83.81,8.68,8.68),
       (89.62,7.51,7.51),(90.03,6.45,6.45))
    return shape(P,(x,y,0.),123,1.0)
def lockpedal(x,y):
    P=((50.43,2.26,4.91),(51.05,4.83,6.11),(52.48,6.21,8.34),(54.25,7.79,8.80),
       (55.91,8.04,8.74),(57.43,7.56,8.71),(58.70,6.11,8.42),(59.52,3.80,7.07))
    def s(u,v,z):return u-1.25*S((z-50.43)/9.09),v+2.48*S((z-51.)/8.)
    return shape(P,(x+10.45,y+25.12,0.),100,.53,False,2,s)
def stage_frame():
    P=((171.,713.,952.),(172.1,740.,974.),(179.,757.,993.),(193.1,776.,1001.),
       (215.8,780.,1008.),(270.7,779.,1009.),(307.6,776.,1005.),(327.6,773.,1001.),
       (337.,756.,984.),(337.21,745.,974.))
    return shape(P,(0.,-426.,0.),215,.30,uvmode="oak")
def stage_mattress():
    P=((330.5,740.,961.),(331.8,757.,987.),(336.31,772.,1001.),(353.3,781.,1006.),
       (376.8,782.2,1006.6),(421.1,782.0,1006.9),(493.9,782.7,1007.4),(548.6,783.4,1007.8),
       (585.21,782.96,1007.51),(604.8,778.72,1005.42),(620.23,770.07,998.51),
       (629.6,743.51,968.2),(632.95,695.4,925.8),(633.07,652.,890.))
    return shape(P,(0.,-426.,0.),229,.324)
def stage_leg(x,y):
    P=((0.,32.11,33.14),(.17,35.33,35.67),(3.77,37.76,37.81),(9.81,39.11,39.13),
       (157.31,40.22,40.41),(176.32,37.4,38.12),(179.39,32.2,32.67))
    return shape(P,(x,y,0.),120,.441,uvmode="oak")
def bedding_band():
    P=((574.82,781.35,1004.6),(575.51,782.96,1007.19),(576.61,784.07,1008.17),(578.93,784.85,1009.19),
       (580.67,784.81,1009.13),(581.93,783.65,1008.10),(582.70,781.41,1006.02),
       (581.72,780.73,1004.46),(576.37,780.57,1003.97))
    return shape(P,(0.,-426.,0.),232,.322,True)
def design():
    yield "Rise_solid_oak_continuous_soft_bridge_deck","wood",desk(),None
    yield "Rise_transverse_bridge_underside_only_torsion_box","steel",framebeam(),None
    for s,x in SPA:
        yield f"Floor_{s}_continuous_fore_aft_ground_runner","steel",runner(x),None
        yield f"Floor_{s}_real_bored_large_travel_receiver","steel",lower(x),None
        yield f"Floor_{s}_base_true_reveal_band","trim",boot(x),None
        yield f"Floor_{s}_slide_lip_through_guide","dark",collar(x),None
        yield f"Floor_{s}_low_profile_retaining_thumb_button","brake",setbutton(x,np.sign(x)),None
        yield f"Rise_{s}_shaped_tapered_insert_column","inner",inner(x),None
        yield f"Rise_{s}_perimeter_to_deck_join_plate","steel",topseat(x),None
        for i in (-1.,1.):
            for j in (-1.,1.):
                yield f"Rise_{s}_face_mount_head_{int(i):+}_{int(j):+}","trim",trimdisc(x+26.8*i,4.07+j*27.2,884.72,4.83),None
        for yid,y in ROWS:
            w=y+9.4
            n=f"Floor_{s}_{yid}"
            yield n+"_independent_polymer_tread","wheel",cast_tire(x,w),None
            yield n+"_central_true_axle_bore_hub","trim",cast_hub(x,w),None
            yield n+"_continuous_swivel_foot_spindle","steel",swivel(x,y),None
            yield n+"_independent_solid_rolling_axle","inner",cast_axle(x,w),None
            for s1,t in ((-1.,"OuterA"),(1.,"OuterB")):
                yield n+"_"+t+"_true_bored_fork_ear","steel",cast_ear(x,w,s1),None
                yield n+"_"+t+"_load_path_into_roll_fork","steel",fork_arm(x,y,s1),None
            if yid=="Rear":
                yield n+"_warm_marked_overmould_brake_tongue","brake",lockpedal(x,y),None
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
    u=a.uv_layers.new(name="Alder Span / continuous oak deck, caster treads and telescoping tube UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Twin-sided overbed bridge at neutral height; four grounded castors. Stage mattress is not included."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Rise_'):o['independent_presentation_height_rise_mm']=RISE
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H265 BUILD COMPLETE",out,flush=True)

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










def authored(g):
    v,f,uv=g;return triangles(np.asarray(v*M,dtype=np.float32).astype(float)*1000.,f)
def solid_column(C,xy,lo,hi):
    h=C.hits(xy,lo,hi)
    assert len(h)>=2,(xy,h,lo,hi)
    return h[0],h[-1]
def xform(a,T,x,y):
    c=math.cos(a);s=math.sin(a);XY=T[:,:2]-np.asarray((x,y))
    return XY@np.asarray(((c,-s),(s,c))).T+np.asarray((x,y))
def proof(Q):
    bd0,D=Q["Rise_solid_oak_continuous_soft_bridge_deck"];bm,BM=Q["Rise_transverse_bridge_underside_only_torsion_box"]
    frame=Columns(D,42.);span=Columns(BM,27.);beds=[]
    bed=np.vstack([stage_mattress()[0],stage_frame()[0]]);bedMin=bed.min(axis=0);bedMax=bed.max(axis=0)
    realfloor=[V for k,(V,T) in Q.items() if k.startswith("Floor_Left") or k.startswith("Floor_Right")]
    P0=np.concatenate(realfloor)
    humanbed=[float(-P0[P0[:,0]<0.,0].max()+bedMin[0]),float(P0[P0[:,0]>0.,0].min()-bedMax[0])]
    assert 27.4<min(humanbed)<36.3,(humanbed,bedMin,bedMax)
    Bb=[V[(abs(V[:,0])<779.0)] for k,(V,T) in Q.items() if k.startswith("Rise_")]
    bridgeZ=np.min(np.vstack(Bb)[:,2]);assert 216.0<bridgeZ-bedMax[2]<228.0
    g0=Columns(authored(stage_mattress()),55.)
    cross=[]
    for offsets in np.linspace(-467.42,307.51,17):
        for x in np.linspace(-682.51,682.48,17):
            for y in np.linspace(-20.6,24.2,11):
                a,b=solid_column(span,(x,y),836.2,896.4)
                c,d=solid_column(g0,(x,y+offsets),325.,639.)
                cross.append(float(a-d))
    assert len(cross)==3179 and min(cross)>219.,(len(cross),min(cross))
    crop=[]
    for x in np.linspace(-676.,676.,17):
        for y in np.linspace(-68.8,82.3,17):
            w=solid_column(g0,(x,y),325.,639.)
            p=solid_column(frame,(x,y),885.,924.)
            assert p[0]>w[1]+245.,(x,y,w,p)
            crop.append(float(p[0]-w[1]))
    casters=[];guides=[];support=[]
    for s,x in SPA:
        c0=np.asarray((x,0.))
        low,LT=Q[f"Floor_{s}_real_bored_large_travel_receiver"]
        wA,A=Q[f"Rise_{s}_shaped_tapered_insert_column"]
        rv,RT=Q[f"Floor_{s}_continuous_fore_aft_ground_runner"]
        Cv,CT=Q[f"Floor_{s}_slide_lip_through_guide"]
        p0,P0a=Q[f"Rise_{s}_perimeter_to_deck_join_plate"]
        d0=float(low[:,2].max()-wA[:,2].min())
        assert 202.6<d0<203.1 and 106.6<d0-RISE<107.1,(s,d0)
        collarT=[];entry=[]
        for z in np.linspace(646.21,650.47,19):
            k=cut(CT,z,2);r=cut(A,z,2)
            collarT+=gaps(k,r,c0,90,.966,1.472,"through retainer working lip",(s,z))
        for z in np.linspace(650.72,652.12,9):
            k=cut(CT,z,2);r=cut(A,z,2)
            entry+=gaps(k,r,c0,90,1.023,1.85,"widening machined entry chamfer",(s,z))
        RA=Columns(RT,9.);PA=Columns(P0a,8.9)
        CL=Columns(LT,12.);co=[]
        for a in np.linspace(0.,TAU,77)[:-1]:
            X=c0+np.array((14.43*np.cos(a),12.47*np.sin(a)))
            K=solid_column(RA,X,63.,121.);P=solid_column(CL,X,105.,125.5)
            # Axial schedule is keyed to actual surfaces at the joined foot.
            assert P[0]<K[-1]<P[1],(s,X,K,P)
            Y=c0+np.array((17.89*np.cos(a),13.23*np.sin(a)))+np.array((.031,2.01))
            J=solid_column(PA,Y,865.,894.);F=solid_column(frame,Y,882.,924.)
            if P[0]<K[-1]<P[1]:
                assert J[0]<F[0]<J[-1],(s,Y,J,F)
            co.append(float(J[-1]-F[0]))
        count=0;vals=[]
        for d in np.linspace(0.,RISE,13):
            T=A+np.array((0.,0.,d))
            for z in np.linspace(wA[:,2].min()+d+4.73,641.17,17):
                J=cut(LT,z,2);K=cut(T,z,2)
                vals+=gaps(J,K,c0,84,1.13,1.94,"real hull bore guides moving column",(s,z,d))
                assert not segment_cross(J,K),(s,z,d)
                count+=1
        for key,yy in ROWS:
            v=yy+9.4
            tag=f"Floor_{s}_{key}";local=np.asarray((v,ZAX))
            WV,W=Q[tag+"_independent_polymer_tread"]
            HV,H=Q[tag+"_central_true_axle_bore_hub"]
            AV,AT=Q[tag+"_independent_solid_rolling_axle"]
            WV0,W0=Q[tag+"_continuous_swivel_foot_spindle"]
            foot=Columns(W0,7.3)
            bone=[];eq=[];shoe=[]
            for key2,p,q in (("_central_true_axle_bore_hub",-10.62,10.62),
                ("_OuterA_true_bored_fork_ear",-16.13,-11.79),("_OuterB_true_bored_fork_ear",11.79,16.13)):
                T=Q[tag+key2][1]
                for w in np.linspace(p,q,19)+x:
                    K=cut(T,w,0);L=cut(AT,w,0)
                    bone+=gaps(K,L,local,82,.217,.455,"actual axle through caster bore",(tag,key2,w),outer=True)
                    assert not segment_cross(K,L)
            for t in np.linspace(-9.65,9.65,14)+x:
                K=cut(H,t,0);J=cut(W,t,0)
                for a in (np.arange(70)+.557)*TAU/70:
                    q=np.array((math.cos(a),math.sin(a)))
                    w=radial(K,local,q,True);u=radial(J,local,q)
                    assert w is not None and u is not None and .53<w-u<1.39,(tag,t,w,u)
                    eq.append(w-u)
            # A round wheel touches the floor along a line, not a fictitious
            # broad pad. Prove the ground line and separately measure the true
            # near-ground tread envelope on the actual triangulated tread.
            floorline=WV[WV[:,2]<.005,:2]
            footPatch=cut(W,.142,2).reshape((-1,2))
            assert len(floorline)>=3 and abs(WV[:,2].min())<.002 and 11.1<np.ptp(floorline[:,0])<11.32
            assert len(footPatch)>35 and 14.3<np.ptp(footPatch[:,0])<17.1 and 4.8<np.ptp(footPatch[:,1])<5.61
            support.extend(footPatch.tolist())
            for w in np.linspace(-4.1,4.09,13):
                for y in np.linspace(-4.18,4.17,13):
                   C=np.asarray((x+w,yy+y))
                   p=solid_column(foot,C,60.,94.);q=solid_column(RA,C,64.,119.)
                   assert p[0]<q[0]<p[1],(tag,C,p,q)
                   shoe.append(float(p[1]-q[0]))
            # Evaluate the real wheel envelope turning about the caster's vertical
            # stem. This demonstrates the floor track stays outside either bed side.
            turns=[]
            for theta in np.linspace(0.,TAU,26):
                edge=xform(theta,WV,x,yy)
                C=float(edge[:,0].min()-bedMax[0]) if x>0. else float(bedMin[0]-edge[:,0].max())
                assert C>24.4,(tag,theta,C)
                turns.append(C)
            casters.append(dict(caster=tag,axle_bore_radial_clearance_mm=[min(bone),max(bone)],
                axle_radial_probes=len(bone),moulded_hub_tread_join_depth_mm=[min(eq),max(eq)],
                attached_swivel_union_checks=len(shoe),motion_track_outer_bed_min_mm=min(turns),
                wheel_nominal_ground_line_width_mm=float(np.ptp(floorline[:,0])),real_tread_near_floor_section_segments=len(footPatch)//2,modeled_brake_tab_present=tag+"_warm_marked_overmould_brake_tongue" in Q))
        guides.append(dict(side=s,neutral_axial_guide_overlap_mm=d0,top_axial_overlap_mm=d0-RISE,
            actual_movement_cross_sections=count,through_collar_clearance_mm=[min(collarT),max(collarT)],
            telescopic_running_radial_mm=[min(vals),max(vals)],main_guide_probe_count=len(vals),guide_cap_probe_count=len(collarT),eased_entry_chamfer_radial_mm=[min(entry),max(entry)],eased_entry_column_probes=len(entry),
            true_upper_deck_joint_pad_contact_probes=len(co)))
    allv=np.vstack([v for v,T in Q.values()]);size=np.ptp(allv,axis=0);S=np.asarray(support)
    assert np.all(abs(size-np.array((1812.84,529.04,922.)))<.27),(size,)
    contact_span=np.ptp(S,axis=0);assert 1706.3<contact_span[0]<1708.9 and 451.0<contact_span[1]<451.92,(contact_span,)
    return dict(neutral_world_size_mm=size.tolist(),high_presentation_height_mm=float(size[2]+RISE),height_travel_mm=RISE,
       two_floor_track_inside_width_mm=float(P0[P0[:,0]>0.,0].min()-P0[P0[:,0]<0.,0].max()),real_foot_tread_contact_envelope_mm=contact_span.tolist(),
       caster_proofs=casters,height_guides=guides,witness_bed_width_mm=float(bedMax[0]-bedMin[0]),
       witness_along_bed_horizontal_body_clearance_mm=humanbed,
       real_mattress_top_clear_below_main_bridge_mm=float(bridgeZ-bedMax[2]),translation_positions_sampled=17,
       actual_bridge_clearance_vertical_columns=len(cross),deck_witness_columns=len(crop),
       note="Stage bedding and fit cuts only, not a strength, stability, load, personal fit or medical claim.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==58
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.12 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,overbed_bridge_legs_rolling_supports=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H265 AUDIT PASS",mode,raw,flush=True)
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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];P=[]
    if view=="raised":
        for o in parts:
            if o.name.startswith("Rise_"):o.location.z+=RISE*M
    if view=="use":
        frame=woven("Stage only / deep walnut bedroom base",(.125,.084,.059),.622,.0,"wood")
        mat=woven("Stage only / warm quiet flax mattress ticking",(.378,.289,.214),.842,.22,"linen")
        head=woven("Stage only / dusk rose brown headboard weave",(.203,.125,.092),.852,.23,"linen")
        pipe=woven("Stage only / soft flax cover piping",(.228,.173,.124),.838,.18,"shirt")
        pillow=woven("Stage only / soft honey cream ordinary bed pillows",(.518,.423,.313),.803,.25,"shirt")
        P.append(obj("Stage only / low bed frame without bridge",stage_frame(),[frame]))
        P.append(obj("Stage only / independent mattress fitted in geometric span",stage_mattress(),[mat]))
        P.append(obj("Stage only / inset room headboard",stage_headboard(),[head]))
        P.append(obj("Stage only / fitted mattress hem and side reveal",bedding_band(),[pipe]))
        for i,y in enumerate((-1366.,514.)):
            for k,x in enumerate((-695.,695.)):
                P.append(obj(f"Stage only / bed frame leg {i} {k}",stage_leg(x,y),[frame]))
        for k,x in enumerate((-352.,352.)):
            P.append(obj(f"Stage only / simple low pillow {k}",stage_pillow(x),[pillow]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,0.,-.000135))
    stage=bpy.data.materials.new("Stage only / earthen wine-stained showroom flooring")
    stage.diffuse_color=(.025,.017,.021,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.031,.028,.032,1.);p.inputs["Roughness"].default_value=.885
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=557.;b.inputs["Strength"].default_value=.136;b.inputs["Distance"].default_value=.000152
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Broad warm diffuse window across oak",(-1.54,-1.99,2.58),375.,.924,1.376,(1.,.943,.856)),
        ("Defined far bronze reflection",(.97,1.12,1.96),258.,.711,1.078,(1.,.874,.754)),
        ("Subtle cooler bedside skin fill",(.82,-1.31,.91),88.,.574,.752,(.901,.941,1.)),
        ("Clean ceramic-feel glint across caster machine edge",(-.52,-.81,.513),43.,.514,.504,(1.,.945,.865)),
    )
    target=(0.,-.05,.57 if view!="casters" else .148)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="use" else y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / low chocolate showroom ambience");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.481,.406,.433,1.);p.inputs["Strength"].default_value=.141
    d=bpy.data.cameras.new("Alder Span / full bridge, lock joints and rolling contact");d.type="ORTHO";d.clip_start=.005;d.clip_end=22.
    o=bpy.data.objects.new("Alder Span / full bridge, lock joints and rolling contact",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.416,-3.12,1.85);aim(o,(0.,0.,.458));framed(o,parts,aspect)
    elif view=="use":
        o.location=(2.39,3.10,2.42);aim(o,(0.,-.412,.462));framed(o,parts+P,aspect)
    elif view=="raised":
        o.location=(-1.32,-3.07,1.69);aim(o,(0.,0.,.529));framed(o,parts,aspect)
    elif view=="back":
        o.location=(-1.83,2.85,1.67);aim(o,(0.,.055,.462));framed(o,parts,aspect)
    elif view=="casters":
        C=np.asarray((.846,.223,.064));o.location=Vector(tuple(C+(.432,.442,.343)));aim(o,C);d.ortho_scale=.261
    else:
        C=np.asarray((.805,-.027,.799));o.location=Vector(tuple(C+(.49,-.81,.299)));aim(o,C);d.ortho_scale=.557
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.46
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H265 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","casters","raised","back"),nargs="?")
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
