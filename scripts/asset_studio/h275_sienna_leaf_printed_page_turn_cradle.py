"""H275 Sienna Leaf: original bedside printed-page turning cradle.
Structural/category references only, not vendor copies:
https://www.pageflip.com/collections/all/products/lite
https://levostore.com/products/levo-book-holder-floor-stand
A temporary paper leaf follows a preloaded manual clamp through a real
spine-parallel editable pivot. No page detection, electronic control, power,
automatic multi-page separation or product performance claim.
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

ASSET="H275";STEM="h275_sienna_leaf_printed_page_turn_cradle";M=.001;TAU=math.tau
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
MATS={
 "oak":("Sienna Leaf / warm pale oak book well and ledges",(.333,.216,.129),.565,.0,"wood"),
 "dark":("Sienna Leaf / dark oxidized walnut underside",(.120,.082,.058),.692,.07,"rubber"),
 "linen":("Sienna Leaf / woven low moss velvet padded base",(.135,.183,.137),.858,.29,"linen"),
 "sienna":("Sienna Leaf / softened terracotta trim at transfer head",(.312,.155,.090),.656,.12,"stone"),
 "metal":("Sienna Leaf / warm satin bronze guide and pivots",(.338,.207,.118),.464,.0,"bronze"),
 "bronze":("Sienna Leaf / deep burnished bronze paper jaw",(.259,.164,.096),.476,.0,"brass"),
 "pad":("Sienna Leaf / low glare recycled bark grip pad",(.123,.104,.076),.856,.08,"rubber"),
}
def G0(v,f,uv=None):
    v,f=data(v,f)
    if uv is None:uv=stack((v[:,0]+.44*v[:,2])/121.,(v[:,1]+.22*v[:,2])/100.)
    return v,f,uv
def glob(g):
    v,f,uv=g;return v@FRAME.T+ORIGIN,f,uv
def local(v):return (v-ORIGIN)@FRAME
def base():
    P=((.62,175.23,125.91),(.8,183.92,132.6),(2.51,188.38,135.14),(5.96,190.17,137.81),
       (11.26,191.33,139.09),(19.73,190.74,138.95),(32.44,189.11,138.33),
       (44.75,186.08,136.4),(54.31,182.97,132.51),(61.09,174.84,124.31),
       (64.68,161.91,113.56),(65.33,144.98,99.85))
    return disc(P,(0.,20.4,0.),142,2,False,.270)
def sole():
    P=((0.,167.91,118.83),(.22,174.93,124.18),(1.29,183.61,130.81),(3.33,184.02,131.15),
       (4.58,179.16,128.23),(5.01,174.91,124.99))
    return disc(P,(0.,20.4,0.),139,2,False,.226)
def under_rails(s):
    P=[]
    for h,y,z,ra,rb in ((0.,-65.7,56.4,4.32,10.92),(.1,-51.27,68.91,6.21,13.56),
       (.12,-20.46,94.69,7.13,13.72),(.22,25.61,144.81,8.07,14.21),
       (.41,55.1,176.48,7.81,13.89),(.42,62.61,183.28,7.19,13.48),
       (.43,71.40,178.63,7.03,13.22),(.47,89.32,142.31,7.25,12.96),
       (.5,97.4,107.12,7.04,12.53),(.48,103.1,75.4,6.19,11.5),
       (.51,104.69,59.62,5.17,10.78)):
        P.append((s*(127.24+2.*h),y,z,ra,rb))
    return tube(P,main=(1.,0.,0.),path_n=146,n=58)
def cushion_seam():
    A=np.arange(243)*TAU/243;C=np.cos(A);S=np.sin(A)
    P=stack(190.91*np.sign(C)*abs(C)**.269,20.4+139.04*np.sign(S)*abs(S)**.269,17.66+.72*np.sin(A*3.17))
    return tube(np.c_[P,.89+.07*np.cos(A*3.53),.84+.08*np.sin(A*3.41)],main=(0.,0.,1.),path_n=None,n=27,loop=True)
def wing(s):
    P=((-11.64,80.53,101.67),(-10.26,87.1,106.14),(-7.2,89.16,109.9),
       (-4.21,89.98,110.21),(2.34,89.94,110.24),(4.31,88.08,108.72),
       (5.31,84.18,105.19),(5.51,77.37,100.91))
    return glob(disc(P,(s*86.94,-1.43,0.),142,2,False,.264))
def spine_support():
    P=((-105.9,4.91,5.68),(-105.4,6.83,6.19),(-100.51,7.77,6.28),
       (-79.45,7.86,6.13),(0.,7.86,6.16),(65.1,7.79,6.04),(98.5,7.81,6.14),
       (104.5,7.09,5.6),(105.7,5.31,5.08))
    return glob(disc(P,(0.,0.,2.2),123,1,False,.378))
def ledge(s):
    x0=s*93.94
    P=((-72.2,6.84,7.51),(-70.5,8.93,10.81),(-62.7,9.94,11.84),
       (-44.3,10.12,12.3),(0.,10.39,12.67),(47.5,10.27,12.18),(65.4,9.52,11.05),
       (72.43,7.84,9.83),(73.31,6.31,8.12))
    return glob(disc(P,(x0,-102.6,8.89),113,0,False,.53))
def upper_support():
    # The hinge is fixed behind this mid-width shoulder; nothing here presses
    # or retains musical sheets along the panel's bottom lip.
    P=((-22.3,2.64,5.71),(-20.91,4.76,7.22),(-16.1,6.82,8.26),
       (-9.48,7.51,9.2),(0.,7.84,9.1),(9.2,7.53,8.81),(17.6,6.63,8.02),(22.19,3.88,6.04))
    return glob(disc(P,(0.,111.17,3.97),103,0,False,.549))
def fixed_bearing():
    P=((116.5,4.92),(116.72,4.86),(119.0,4.84),(125.1,4.84),(132.05,4.87),(133.0,4.96),
       (133.76,6.68),(133.61,8.86),(132.6,10.0),(130.24,10.52),(119.6,10.38),
       (117.39,9.83),(116.28,8.09),(116.37,6.2))
    return glob(disc(P,(0.,0.,NV),132,1,True))
def fixed_body():
    P=((112.7,10.41,9.12),(113.64,14.82,12.91),(116.22,19.89,14.67),(121.16,21.41,15.13),
       (128.83,21.12,14.81),(133.97,19.76,14.11),(137.91,16.64,13.11),(138.2,12.29,10.04),
       (136.68,10.42,10.05),(131.31,10.36,10.04),(121.88,10.22,10.02),(113.3,10.44,10.13))
    return glob(disc(P,(0.,0.,NV),136,1,True,.556))
def axle():
    P=((107.39,3.98),(108.24,5.91),(111.72,6.31),(114.11,5.65),(115.89,4.52),(135.72,4.52),
       (136.64,4.73),(139.62,5.3),(143.62,5.45),(144.33,4.88))
    return glob(disc(P,(0.,0.,NV),130,1,False))
def handturn():
    P=((139.34,7.31,7.64),(139.73,10.21,11.03),(141.11,12.1,12.91),(145.32,12.73,13.19),
       (151.43,12.78,13.21),(154.37,11.41,11.94),(155.43,9.31,9.56),(156.44,6.4,6.89))
    return glob(disc(P,(0.,0.,NV),108,1,False,.711))
def carrier():
    P=((-.34,111.8,NV,3.49,4.93),(5.36,112.31,NV+.74,3.23,4.54),
       (20.12,113.57,NV+.89,3.02,4.34),(42.08,116.69,NV+1.26,3.00,4.12),
       (68.11,119.31,NV+1.51,2.95,4.05),(90.51,119.8,NV+1.63,2.90,4.0),
       (108.16,116.37,NV+1.72,2.88,3.92),(115.22,111.03,NV+1.72,2.80,3.88),
       (116.01,104.92,NV+1.71,2.78,3.8))
    return glob(tube(P,main=(0.,0.,1.),path_n=131,n=61))
def clamp(s):
    # Separate miniature pads around one deliberately preloaded leaf.
    z=(15.00 if s>0 else 12.87)
    P=((z-.97,7.32,5.11),(z-.77,8.44,6.43),(z-.34,9.29,7.55),
       (z+.34,9.46,7.63),(z+.73,8.92,6.98),(z+.91,7.63,5.51))
    return glob(disc(P,(116.13,101.39,0.),112,2,False,.415))
def clamp_link():
    P=((117.6,106.49,10.68,1.72,2.35),(117.64,111.41,10.92,1.82,2.68),
       (117.65,114.4,12.18,1.8,2.39),(117.62,115.71,14.41,1.74,2.41),
       (117.62,114.21,17.48,1.82,2.63),(117.62,111.1,18.53,1.73,2.51),
       (117.63,106.61,17.46,1.61,2.35))
    return glob(tube(P,main=(1.,0.,0.),path_n=76,n=38))
def top_pinmark():
    return glob(oval((0.,155.68,NV+.211),(4.57,1.74,1.28),.651,axis=1,n=72))
def anchor_plate(k):
    return glob(oval((k*127.74,44.,-11.),(14.7,20.49,4.77),.35,n=87))
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Fixed_wide_textile_cushion_bed_base","linen",base())
    A("Fixed_warm_cocoa_bottom_soft_sole","dark",sole())
    A("Fixed_cushion_gapped_perimeter_binding","sienna",cushion_seam())
    for sg,k in ((-1,"L"),(1,"R")):
        A(f"Fixed_angled_back_load_spreading_rail_{k}","oak",under_rails(sg))
        A(f"Fixed_{k}_curved_book_support_wing","oak",wing(sg))
        A(f"Fixed_{k}_low_book_edge_ledge","oak",ledge(sg))
        A(f"Fixed_closed_rail_plate_{k}","dark",anchor_plate(sg))
    A("Fixed_low_fabric_spine_trough","pad",spine_support())
    A("Fixed_central_upper_axis_saddle","oak",upper_support())
    A("Fixed_bedside_transfer_housing_with_through_center","sienna",fixed_body())
    A("Fixed_bronze_genuinely_bored_spine_bearing","bronze",fixed_bearing())
    A("Move_page_carrier_axle","metal",axle())
    A("Move_manual_scalloped_transfer_wheel","sienna",handturn())
    A("Move_Single_Leaf_spine_axis_carrier_arm","metal",carrier())
    A("Move_intentional_upper_leaf_clamp_face","pad",clamp(1))
    A("Move_intentional_lower_leaf_clamp_face","pad",clamp(-1))
    A("Move_captured_leaf_clamp_curve","bronze",clamp_link())
    A("Move_molded_thumb_index_touch","metal",top_pinmark())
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
    u=a.uv_layers.new(name="Sienna Leaf / actual wood and textured coated pivot UV")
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






def loadable_leaf():
    N=84;M0=94
    U,V=np.meshgrid(np.linspace(0.,1.,N),np.linspace(0.,1.,M0))
    Y=-98.1+206.4*V
    X=(145.22-1.666*S((abs(V-.5)-.45)/.05))*U
    Z=13.688+.381*np.exp(-X/68.)+.0185*np.sin(Y*.049-X*.052)
    T=stack(X,Y,Z).reshape(-1,3);T1=stack(X,Y,Z+.243).reshape(-1,3);P=np.concatenate((T,T1),axis=0)
    F=[];F1=[];total=M0*N
    for j in range(M0-1):
        for i in range(N-1):
            k=j*N+i;a=(k,k+1,k+N+1,k+N);F.append(a[::-1]);F1.append(tuple(total+i for i in a))
    rim=list(range(N))+[i*N+N-1 for i in range(1,M0)]+list(range(total-2,total-N-1,-1))+[i*N for i in range(M0-2,0,-1)]
    for i,j in enumerate(rim):
        k=rim[(i+1)%len(rim)];F.append((j,k,total+k,total+j))
    return glob(G0(P,F+F1))
def axis_elements(s):
    A=bpy.data.objects.new("Printed_leaf_turn_axis",None)
    A.empty_display_type="PLAIN_AXES";A.empty_display_size=.015
    A.location=tuple(PVEC*M)
    A["manual_leaf_transport"]=True
    s.collection.objects.link(A)
    return A
def hinge_angle(node,t):
    node.rotation_mode="AXIS_ANGLE"
    node.rotation_axis_angle=(t,0.,C0,S0)
def parent_at_axis(o,node):
    o.parent=node;o.location=tuple(-float(x) for x in node.location)
def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="A passive book cradle plus one active printed-leaf transfer pivot; book itself only a photo actor."
    pivot=axis_elements(s)
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Move_"):parent_at_axis(o,pivot)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def auth(g):
    v,f=g[:2];p=local(v);return p,triangles(p,f)
def sec(T,x,av=0):return cut(T[1],float(x),av)
def pturn(v,theta):
    # Coordinate analytics are in the board's own frame. The Blender axis
    # runs exactly parallel to that frame's local spine direction.
    x,y,z=np.asarray(v).T;z=z-NV
    c,s=math.cos(theta),math.sin(theta)
    return stack(x*c+z*s,y,-x*s+z*c+NV)
def spring(Q):
    A=Q["Fixed_bronze_genuinely_bored_spine_bearing"];B=Q["Move_page_carrier_axle"]
    K=Q["Fixed_bedside_transfer_housing_with_through_center"];c=np.asarray((0.,NV));R=[];S1=[]
    for v in np.linspace(117.19,132.87,29):
        U=sec(A,v,1); V=sec(B,v,1)
        R.extend(gaps(U,V,c,83,.300,.502,"actual spine-parallel arm journal",float(v),True))
        X=sec(K,v,1)
        for angle in (np.arange(51)+.271)*TAU/51.:
            d=np.array((math.cos(angle),math.sin(angle)));a=radial(X,c,d);b=radial(U,c,d,True)
            assert a is not None and b is not None and a-b>-.93,(v,a,b)
            S1.append(a-b)
    return R,S1
def page_witness(Q):
    L=auth(loadable_leaf())
    upper=Q["Move_intentional_upper_leaf_clamp_face"];lower=Q["Move_intentional_lower_leaf_clamp_face"]
    d=[];f=[];g=[]
    for x in np.linspace(111.79,120.74,29):
        U=sec(upper,x);B=sec(lower,x);P=sec(L,x)
        for y in np.linspace(98.32,104.8,27):
            X=line(U,y);Y=line(B,y);z=line(P,y)
            assert len(X)==len(Y)==len(z)==2,(x,y,X,Y,z)
            assert 2.67>X[0]-Y[-1]>.224 and .226<z[-1]-z[0]<.252,(x,y,X,Y,z)
            assert -.062<X[0]-z[-1]<.26 and -.129<z[0]-Y[-1]<.205,(x,y,X,Y,z)
            d.append((float(z[0]-Y[-1]),float(X[0]-z[-1])))
    V=L[0];P=V[(V[:,0]>105.3)&(V[:,1]>95.99)]
    H=upper[0];B=lower[0]
    end=None
    for a in np.linspace(0.,FINISH,30):
        flat=pturn(P,a)
        if -.57>a>-2.6:
            assert flat[:,2].min()>67.
        end=flat
        for z in (H,B):
            if a==0.:continue
            now=pturn(z,a);f.append(float(now[:,2].max()))
        g.append(float(np.linalg.norm(flat[:,[0,2]]-np.array((0.,NV)),axis=1).max()))
    assert end[:,0].max()<-101.0 and end[:,2].min()>34.0
    assert np.ptp(g)<1.e-9 and max(f)>129. and len(d)==783
    return np.asarray(d),g,float(end[:,0].max())
def ison(Q):
    r=Q["Fixed_left_closed_rail_plate"] if "Fixed_left_closed_rail_plate" in Q else Q["Fixed_closed_rail_plate_L"]
    b=Q["Fixed_L_curved_book_support_wing"]
    pts=[]
    for x in np.linspace(-138.11,-116.82,23):
        U=sec(r,x);V=sec(b,x)
        for y in np.linspace(35.63,53.57,17):
            a=line(U,y);q=line(V,y)
            assert len(a)==len(q)==2,(x,y,a,q)
            assert a[-1]>q[0] and a[0]<q[0],(x,y,a,q)
            pts.append(float(a[-1]-q[0]))
    return len(pts)
def native_proof(root,parts):
    if not hasattr(root.matrix_world,"to_3x3"):return None
    assert np.max(np.abs(np.asarray(root.matrix_world.to_3x3())-np.eye(3)))<.00021
    d=[];S=[]
    for o in parts:
        if not o.name.startswith("Move_"):continue
        a=list(o.data.vertices)[::max(1,len(o.data.vertices)//46)]
        g=local(np.asarray([tuple(o.matrix_world@q.co) for q in a])*1000.)
        S.append((o,a,g))
    try:
        for t in (TURN*.41,TURN,FINISH):
            hinge_angle(root,t);bpy.context.view_layer.update()
            for o,a,g in S:
                v=local(np.asarray([tuple(o.matrix_world@z.co) for z in a])*1000.)
                d.extend(np.linalg.norm(v-pturn(g,t),axis=1).tolist())
        assert len(d)>928 and max(d)<.077,(len(d),max(d))
    finally:
        hinge_angle(root,0.);bpy.context.view_layer.update()
    return dict(native_moving_part_transform_samples=len(d),max_coordinate_difference_mm=max(d))
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==22,(len(mesh),len(D))
    root=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Printed_leaf_turn_axis")
    assert np.linalg.norm(np.asarray(tuple(root.matrix_world.translation))*1000.-PVEC)<.003
    Q={};A={};W=[]
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if n.startswith("Move_"):assert o.parent==root,(n,o.parent)
        V=local(v);W.append(v)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=V[np.asarray(t)]
        else:P=triangles(V,f)
        Q[n]=(V,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
                                  volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D) and sum(n.startswith("Move_") for n in Q)==7
    radial,cp=spring(Q);slit,steps,f=page_witness(Q);contact=ison(Q)
    result=dict(asset=ASSET,format=mode,objects=A,mechanical_one_printed_leaf_transfer=dict(
       world_size_mm=np.ptp(np.concatenate(W),axis=0).tolist(),real_transfer_rotation_deg=-math.degrees(FINISH),
       actual_spine_bearing_radial_checks=len(radial),clear_axial_bore_gap_radial_mm=[min(radial),max(radial)],
       case_outer_seat_covered_bearing_checks=len(cp),actual_preloaded_leaf_jaw_contact_cross_sections=len(slit),
       jaws_to_stage_leaf_clearances_mm=[float(slit.min()),float(slit.max())],
       tested_page_transfer_poses=len(steps),loaded_leaf_at_last_pose_the_other_side_mm=f,
       board_to_fixed_rail_underside_checks=contact,native_motion=native_proof(root,mesh),
       scope="Geometry and visual single preloaded paper transfer only, no physical load or automatic separation design."),blender=bpy.app.version_string)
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












def prop_book(parts,view,holder):
    cover=woven("Stage only / warm sage book cover",(.185,.228,.150),.678,.25,"linen")
    paper=woven("Stage only / warm cream paper stock",(.519,.407,.276),.854,.04,"shirt")
    ink=woven("Stage only / quiet abstract print stripes",(.190,.154,.116),.837,.01,"base")
    note=woven("Stage only / brighter thin transported leaf",(.558,.447,.331),.822,.07,"base")
    def add(n,k,H):
        o=obj("Stage only / "+n,H,[k]);parts.append(o);return o
    for j,sg in enumerate((-1,1)):
        o=add("covered book board "+str(j+1),cover,glob(disc(((4.17,68.85,100.2),(4.21,71.17,102.39),
          (5.72,71.29,102.41),(6.39,69.81,101.1)),(sg*70.13,1.24,0.),126,2,False,.204)))
        add("cream physically bound pages "+str(j+1),paper,glob(disc(((5.94,66.38,96.5),(6.18,69.46,98.34),
          (7.21,69.62,98.44),(10.24,70.08,99.61),(12.23,69.71,99.4),(13.01,68.11,97.79)),
          (sg*70.9,-.93,0.),128,2,False,.215)))
        F=[]
        for k,y in enumerate(np.linspace(-64.51,80.23,26)):
            n=math.sin(y*.117)+.27*math.cos(y*.064)
            x=sg*(70.4+2.81*(sg+1))
            P=[(x+t*(42.6+n*.83-.35*(k%3)),y+.13*np.sin(t*.783),13.12,.154,.16)
               for t in np.linspace(-1.,1.,15)]
            F.append(tube(P,main=(0.,0.,1.),path_n=None,n=12)[:2])
        add("unreadable geometric type impression "+str(j+1),ink,glob(G0(*concat(F))))
    leaf=add("one thin staged physical travelling paper leaf",note,loadable_leaf())
    parent_at_axis(leaf,holder)
    T=[]
    for i,y in enumerate(np.linspace(-68.,82.7,27)):
        U=np.linspace(25.5+(i%5)*3.2,120.4-(i%3)*4.2,31)
        F=np.asarray([13.946+.381*np.exp(-x/68.)+.0185*np.sin(y*.049-x*.052) for x in U])
        R=np.c_[U,np.ones(len(U))*y,F,np.full(len(U),.118),np.full(len(U),.081)]
        T.append(tube(R,main=(0.,0.,1.),path_n=None,n=10)[:2])
    inkleaf=add("non-text motif carried with the loaded leaf",ink,glob(G0(*concat(T))))
    parent_at_axis(inkleaf,holder)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    axis=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Printed_leaf_turn_axis")
    if view in ("use","turn","finish"):prop_book(props,view,axis)
    if view in ("turn","finish"):hinge_angle(axis, TURN if view=="turn" else FINISH)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=12.,location=(0.,0.,-.00014))
    stage=bpy.data.materials.new("Stage only / warmly blackened chestnut and cherry linen")
    stage.diffuse_color=(.030,.019,.024,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.021,.026,1.);p.inputs["Roughness"].default_value=.874
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=741.;b.inputs["Strength"].default_value=.149;b.inputs["Distance"].default_value=.000117
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lamps=(
        ("Window through thin linen shows actual page edge",(-.61,-.774,.646),123.,.39,.575,(1.,.937,.861)),
        ("Warm coat rim touches the brass shoulder",(.517,.485,.646),117.,.342,.587,(1.,.866,.734)),
        ("Mild neutral reflected cloth",(.63,-.419,.455),32.,.306,.36,(.902,.947,1.)),
        ("Faint hinge glint",(-.342,.332,.334),11.3,.204,.23,(1.,.866,.794)),
    )
    target=(0.,.011,.173)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / muted berry wood studio backdrop");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.449,.375,.375,1.);p.inputs["Strength"].default_value=.103
    d=bpy.data.cameras.new("Sienna Leaf / physical paper transfer macro");d.type="ORTHO";d.clip_start=.001;d.clip_end=13.
    o=bpy.data.objects.new("Sienna Leaf / physical paper transfer macro",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.557,-.761,.434);aim(o,(0.,.026,.137));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.337,-.822,.522);aim(o,(0.,.024,.133));framed(o,parts+props,aspect)
    elif view=="turn":
        o.location=(.533,-.585,.621);aim(o,(.016,.005,.175));framed(o,parts+props,aspect)
    elif view=="finish":
        o.location=(-.373,-.872,.592);aim(o,(-.013,.02,.152));framed(o,parts+props,aspect)
    elif view=="back":
        o.location=(-.452,.712,.468);aim(o,(0.,.028,.151));framed(o,parts,aspect)
    else:
        o.location=(.368,-.375,.455);aim(o,(.055,.062,.248));d.ortho_scale=.292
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
    p.add_argument("view",choices=("hero","detail","use","turn","finish","back"),nargs="?")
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
