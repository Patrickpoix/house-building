"""H266 Quiet Rise: original visual-only adult bedside transfer grip.
Function references (not copies, no assembly, safety or medical advice):
https://stander.com/products/bedcane
https://stander.com/pages/8000-ez-adjust-bed-rail-support
Compact upholstered grip, twin bored guides and real tether eyelets in a
broad low accent oak deck. Stage bedding is never exported. Not a guardrail;
do not fabricate or use as a physical assistive device from this digital asset.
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

ASSET="H266";STEM="h266_quiet_rise_bedside_assist_grip";M=.001;TAU=math.tau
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





def plate_builder():
    v=[];i={};f=[]
    def point(x):
        k=tuple(np.round(x,8))
        if k not in i:i[k]=len(v);v.append(k)
        return i[k]
    def batch(points):return [point(q) for q in points]
    def strip(a,b):
        f.extend((a[j],b[j],b[(j+1)%len(a)],a[(j+1)%len(a)]) for j in range(len(a)))
    def close(a,b):
        f.extend((a[j],a[j+1],b[j+1],b[j]) for j in range(len(a)-1))
    def mesh():return data(v,f)
    return batch,strip,close,mesh


HX=35.15;YP=(-86.,86.);RISE=76.;PX=-555.;PY=(-84.,84.)
MATS={
 "oak":("Quiet Rise / golden toasted oak anchor deck",(.337,.195,.097),.512,.0,"wood"),
 "body":("Quiet Rise / brushed matt coffee coated frame",(.138,.098,.066),.586,.0,"stone"),
 "slide":("Quiet Rise / pale warm titanium upper guide",(.303,.222,.149),.423,.0,"bronze"),
 "trim":("Quiet Rise / soft dark copper joinery",(.312,.175,.104),.391,.0,"brass"),
 "grip":("Quiet Rise / warm saddle matte soft hand pad",(.249,.118,.056),.682,.14,"rubber"),
 "soft":("Quiet Rise / muted cacao soft weave and cushion",(.106,.081,.062),.796,.1,"linen"),
 "fast":("Quiet Rise / satin bronze mounting caps",(.363,.238,.162),.382,.0,"metal"),
}
def board():
    add,strip,close,mesh=plate_builder();N=30;t=np.arange(N)/N
    for i,(u,v) in enumerate(((-163.,0.),(0.,163.))):
        x=np.r_[-669.7+732.1*t,62.4+0.*t,62.4-732.1*t,-669.7+0.*t]
        y=np.r_[u+0.*t,u+(v-u)*t,v+0.*t,v-(v-u)*t]
        d=(x+303.65)/366.05;e=y/163.
        xx=x-28.12*np.sign(d)*abs(d)**8*abs(e)**6
        yy=y-20.9*np.sign(e)*abs(e)**8*abs(d)**9
        C=np.array((PX,PY[i]));Q=stack(xx,yy);D=unit(Q-C)
        def inner(z,R,W,p=3.):
            r=(abs(D[:,0]/R)**p+abs(D[:,1]/W)**p)**(-1./p)
            H=C+D*r[:,None];return add(stack(H[:,0],H[:,1],z+0.*D[:,0]))
        P0=np.array((-303.65,0.))
        O=(Q-P0)*np.array((.994,.982))+P0
        top=add(stack(O[:,0],O[:,1],19.16+0.*xx));bot=add(stack(O[:,0],O[:,1],1.76+0.*xx))
        A=[top,inner(19.16,15.63,23.43),inner(18.76,14.57,22.38),inner(17.93,13.41,21.19),
           inner(16.27,12.48,20.41),inner(14.25,12.14,20.01),inner(8.69,12.14,19.98),
           inner(4.09,12.33,20.25),inner(2.51,13.51,21.34),inner(1.76,15.12,22.58),bot]
        for a,b in zip(A[:-1],A[1:]):strip(a,b)
        def span(B,start,end):return [B[k%(4*N)] for k in range(start,end+1)]
        F=add(stack(xx,yy,17.65+0.*xx));L=add(stack(xx,yy,3.27+0.*xx))
        for u,w in ((N,2*N),(3*N,4*N))+(((0,N),) if i==0 else ((2*N,3*N),)):
            for a,b in ((top,F),(F,L),(L,bot)):close(span(a,u,w),span(b,u,w))
    v,f=mesh()
    return v,f,stack((v[:,1]+164.)/329.,(v[:,0]+670.)/780.)
def shape(P,C=(0.,0.,0.),n=120,e=.42,axis=2,loop=False,wood=False):
    a=np.arange(n)*TAU/n;X=np.sign(np.cos(a))*abs(np.cos(a))**e;Y=np.sign(np.sin(a))*abs(np.sin(a))**e
    V=[];F=[]
    for z,rx,ry in P:
        x=X*rx;y=Y*ry;ax=z+0.*x
        V.extend(stack(x,y,ax) if axis==2 else stack(ax,x,y) if axis==0 else stack(x,ax,y))
    for j in range(len(P) if loop else len(P)-1):F+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(np.asarray(V)+np.asarray(C),F)
    uv=stack((v[:,1]+164.)/329.,(v[:,0]+670.)/780.) if wood else stack(np.tile(a/TAU,len(P)),v[:,axis]/107.)
    return v,f,uv
def footstrip(y):
    P=((-581.,16.,.64),(-578.1,23.2,.92),(-572.8,26.21,1.01),(-552.3,27.31,1.06),
       (-437.21,27.56,1.07),(-327.43,27.45,1.07),(-186.6,27.59,1.07),(-91.8,27.32,1.07),
       (-23.83,26.81,1.04),(1.83,24.59,1.01),(8.63,18.21,.86),(10.45,13.2,.52))
    return shape(P,(0.,y,1.07),118,.32,0)
def heel():
    P=((17.91,66.21,133.3),(18.23,83.30,137.78),(19.06,91.37,140.8),
       (20.41,96.73,143.98),(22.37,97.25,144.46),(25.08,96.40,143.28),
       (26.62,91.04,139.65),(27.31,80.54,134.59),(27.6,65.41,120.4))
    return shape(P,(-34.,0.,0.),194,.329)
def tube(y):
    P=((25.22,18.59,18.34),(25.36,23.67,22.61),(26.83,24.62,23.51),
       (33.42,24.93,23.71),(48.56,23.93,23.14),(71.23,21.86,21.91),
       (113.29,21.66,21.82),(155.07,21.57,21.74),(207.12,21.61,21.77),
       (258.8,21.63,21.74),(275.12,21.61,21.71),(280.42,21.51,21.58),
       (283.42,20.46,20.51),(284.25,19.13,19.03),(284.35,17.83,17.78),
       (283.9,16.98,16.91),(282.93,16.79,16.75),(280.14,16.75,16.71),
       (259.81,16.71,16.66),(206.88,16.68,16.70),(161.72,16.73,16.71),
       (116.01,16.77,16.78),(67.31,16.75,16.77),(45.13,16.45,16.49),(38.22,15.81,15.74),
       (34.1,14.86,14.62),(32.64,11.41,11.61))
    return shape(P,(HX,y,0.),132,.625)
def shroud(y):
    P=((270.1,21.98,22.14),(279.45,21.90,22.08),(282.43,21.86,21.97),
       (284.72,20.70,20.61),(285.56,18.54,18.42),(286.77,16.86,16.79),
       (288.47,16.70,16.62),(293.12,16.70,16.62),(294.83,16.91,16.84),
       (295.31,17.77,17.68),(295.41,19.17,19.13),(295.12,22.52,22.62),
       (293.37,23.61,23.72),(289.11,23.86,23.97),(280.23,24.09,24.29),
       (273.25,23.91,24.03),(270.1,23.17,23.42))
    return shape(P,(HX,y,0.),132,.625,loop=True)
def fasten(x,y):
    P=((24.,2.37,2.37),(24.2,3.21,3.21),(25.39,4.01,4.01),(26.43,4.36,4.36),
       (27.03,4.91,4.91),(27.84,5.23,5.23),(28.8,5.18,5.18),
       (29.33,4.61,4.61),(29.55,3.71,3.71),(29.61,2.28,2.28))
    return shape(P,(x,y,0.),80,1.)
def knob(y):
    P=((54.17,3.52,3.52),(56.05,5.14,5.14),(58.81,5.44,5.44),
       (60.1,8.71,8.71),(61.49,9.18,9.18),(64.01,9.05,9.05),(65.65,8.13,8.13),
       (66.43,6.11,6.11),(66.61,3.21,3.21))
    return shape(P,(0.,y,279.53),96,1.,axis=0)
def fitcurve(P,num):
    P=np.asarray(P,float);D=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
    t=np.linspace(0.,D[-1],num)
    return np.stack([cubic(t,D,P[:,i]) for i in range(P.shape[1])],axis=-1)
def sweep(P,n=112,mode="loop"):
    a=np.arange(n)*TAU/n;F=[];T=unit(np.gradient(P[:,:3],axis=0))
    B=unit(np.cross(T,(1.,0.,0.) if mode=="loop" else (0.,1.,0.)));X=unit(np.cross(B,T))
    r=P[:,3,None]*np.cos(a)[None,:];s=P[:,4,None]*np.sin(a)[None,:]
    V=P[:,None,:3]+r[:,:,None]*X[:,None,:]+s[:,:,None]*B[:,None,:]
    for k in range(len(P)-1):F+=rows(k*n,(k+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(V.size//3-1,V.size//3-1-n,-1))))
    A,f=data(V.reshape((-1,3)),F);U=np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]/174.,n)
    return A,f,stack(np.tile(a/TAU,len(P)),U)
def loop_path():
    Q=((HX,-86.,142.3,13.62,13.58),(HX,-86.,146.9,15.21,15.21),
       (HX,-86.,154.34,15.52,15.53),(HX,-86.,189.82,15.58,15.55),(HX,-86.,249.19,15.58,15.56),
       (HX,-86.,292.51,15.58,15.58),(HX-1.18,-86.05,320.04,15.58,15.56),
       (HX-4.29,-86.06,347.61,15.62,15.63),(HX-8.18,-83.97,373.93,15.68,15.68),
       (HX-12.02,-76.61,396.0,15.79,15.68),(HX-14.68,-60.81,412.76,15.88,15.73),
       (HX-16.12,-42.85,421.89,15.76,15.81),(HX-17.18,-21.88,426.93,15.82,15.81),
       (HX-17.81,0.0,428.84,15.93,15.96))
    return Q+tuple((x,-y,z,rx,ry) for x,y,z,rx,ry in reversed(Q[:-1]))
def gripzone():
    # Same neutral path as the contained tubular bow, not a separate inflecting path.
    P=fitcurve(loop_path(),361)
    R=P[(P[:,2]>408.9)&(abs(P[:,1])<63.4)].copy()
    a=S((63.4-abs(R[:,1]))/14.2)
    R[:,3]+=.41+3.57*a;R[:,4]+=.56+3.66*a
    return sweep(R,140)
def strap(y):
    x=PX
    P=((-26.21,19.789),(-11.42,19.789),(-3.74,19.844),(-.34,19.72),(.11,19.06),(.43,17.97),
       (.41,14.17),(.39,8.24),(.31,5.38),(-.49,3.41),(-2.0,.96),(-6.31,.76),(-14.12,.77),
       (-38.12,.81),(-60.31,.81))
    return sweep(fitcurve([(x+a,y,z,14.72,.59) for a,z in P],241),128,mode="strap")
def mend(y):
    P=((19.96,8.47,14.41),(20.11,8.89,14.64),(20.48,8.74,14.48),(20.78,8.33,14.37),
       (21.09,7.28,13.94),(21.20,5.76,12.97))
    return shape(P,(PX-15.1,y,0.),96,.322)
def stage_bed():
    X=-849
    P=((-280.91,717.,362.),(-279.42,746.,376.1),(-270.72,770.,388.),
       (-249.31,782.,393.4),(-207.,784.7,397.1),(-100.41,785.2,397.1),(-27.42,785.1,396.9),
       (-5.0,779.9,391.),(-.10,768.6,379.),(0.,758.31,367.))
    return shape(P,(X,0.,0.),190,.323,wood=True)
def stage_mattress():
    P=((23.81,726.1,366.1),(24.62,740.9,378.3),(29.61,762.1,387.7),(41.32,778.4,398.6),
       (65.06,784.2,401.1),(103.91,784.9,401.7),(175.91,784.9,401.4),(227.61,782.3,398.3),
       (249.8,763.1,383.8),(262.89,720.1,359.8),(264.39,673.84,311.75))
    return shape(P,(-849.,0.,-1.88),196,.322)
def stage_hem():
    P=((232.52,780.1,396.82),(233.67,782.22,398.53),(236.62,782.81,399.07),
       (237.53,782.49,398.7),(238.12,781.73,398.03),(237.94,779.58,396.51),(233.09,779.17,396.12))
    return shape(P,(-849.,0.,-1.88),192,.325,loop=True)
def design():
    yield "Fixed_continuous_oak_bed_anchor_two_true_tether_slots","oak",board(),None
    yield "Fixed_front_floor_protection_strip","soft",footstrip(-127.),None
    yield "Fixed_rear_floor_protection_strip","soft",footstrip(127.),None
    yield "Fixed_thin_side_mount_saddle","body",heel(),None
    yield "Rise_single_swept_hand_loop_with_two_insert_ends","slide",sweep(fitcurve(loop_path(),361),148),None
    yield "Rise_warm_contoured_short_palm_overmould","grip",gripzone(),None
    for Y,n in zip(YP,("Front","Rear")):
        yield f"Fixed_{n}_guide_true_blind_bore_post","body",tube(Y),None
        yield f"Fixed_{n}_external_through_guide_bezel","trim",shroud(Y),None
        yield f"Fixed_{n}_textured_release_press_crown","grip",knob(Y),None
        for d,k in ((-1.,"Inboard"),(1.,"Outboard")):
            yield f"Fixed_{n}_{k}_saddle_fastener","fast",fasten(HX-33.,Y+d*18.74),None
    for y,n in zip(PY,("Near","Far")):
        yield f"Fixed_{n}_opposed_woven_tether_return","soft",strap(y),None
        yield f"Fixed_{n}_tether_eased_seam_patch","soft",mend(y),None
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
    u=a.uv_layers.new(name="Quiet Rise / sealed oak base, matte grip and guide UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Digital-only short bedside grip; mattress actor not included."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Rise_'):o['independent_presentation_height_rise_mm']=RISE
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H266 BUILD COMPLETE",out,flush=True)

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
    h=C.hits(xy,lo,hi);assert len(h)>=2,(xy,h,lo,hi)
    return h[0],h[-1]
def prove(Q):
    boardV,BT=Q["Fixed_continuous_oak_bed_anchor_two_true_tether_slots"]
    body,B=Q["Rise_single_swept_hand_loop_with_two_insert_ends"]
    gv,GT=Q["Rise_warm_contoured_short_palm_overmould"]
    _,ST=Q["Fixed_thin_side_mount_saddle"];bl=Columns(BT,11.);sm=Columns(ST,6.)
    di=Columns(authored(stage_bed()),27.);ma=Columns(authored(stage_mattress()),28.)
    # This molded skin intentionally contains the rigid frame; its outside
    # must not cross the contained surface. Read real concentric sections.
    skin=[]
    for y0 in np.linspace(-44.41,44.57,21):
        a=cut(GT,y0,1);b=cut(B,y0,1)
        W=b.reshape((-1,2));C=.5*(W.min(axis=0)+W.max(axis=0))
        skin+=gaps(a,b,C,96,2.76,4.68,"rounded palm material covers solid loop",y0,outer=True)
        assert not segment_cross(a,b),y0
    lift=[];beds=[];loop_fit=[];tethers=[]
    for y,n in zip(YP,("Front","Rear")):
        V,L=Q[f"Fixed_{n}_guide_true_blind_bore_post"];C,CT=Q[f"Fixed_{n}_external_through_guide_bezel"]
        center=np.array((HX,y));co=[];CL=Columns(L,6.)
        stems=B[(B[...,1].min(axis=1)<y+35.)&(B[...,1].max(axis=1)>y-35.)]
        for dy in np.linspace(-13.09,13.07,16):
            for dx in np.linspace(-12.61,12.52,15):
                F=solid_column(sm,center+(dx,dy),16.68,28.41)
                PL=solid_column(CL,center+(dx,dy),24.2,45.8)
                assert PL[0]<F[-1]<PL[-1],(n,dx,dy,F,PL)
                co.append(float(F[-1]-PL[0]))
        ends=body[abs(body[:,1]-y)<14.]
        neutral=float(C[:,2].max()-ends[:,2].min())
        assert 152.8<neutral<153.6 and 76.8<neutral-RISE<77.6,(n,neutral)
        S0=[];fit=[]
        for q in np.linspace(0.,RISE,17):
            R=stems+np.array((0.,0.,q))
            for z in np.linspace(ends[:,2].min()+q+9.36,282.17,17):
                H=cut(L,z,2);K=cut(R,z,2)
                v=fit_check(H,K,center,n,q,z);fit.extend(v);S0.append((q,z))
                assert not segment_cross(H,K),(n,q,z,"insert crosses real receiver")
        v=[]
        for z in np.linspace(289.14,293.73,13):
            for q in (0.,26.,55.,RISE):
                H=cut(CT,z,2);K=cut(stems+np.array((0.,0.,q)),z,2)
                v+=fit_check(H,K,center,n,q,z);assert not segment_cross(H,K)
        lift.append(dict(side=n,neutral_axial_overlap_mm=neutral,max_staged_rise_overlap_mm=neutral-RISE,
           actual_motion_sections=len(S0),bore_wall_radial_fit_mm=[min(fit),max(fit)],receiver_probe_count=len(fit),
           upper_collar_probe_count=len(v),actual_saddle_post_attachment_columns=len(co)))
    # The two low deck eyelets are perforated fully and route the genuine
    # rebound textile ends. Thin fabric in a model does not validate restraint.
    for y,n in zip(PY,("Near","Far")):
        VV,VT=Q[f"Fixed_{n}_opposed_woven_tether_return"];VT0=Columns(VT,4.)
        C=np.array((PX,y));out=[];dcs=0;loop=[]
        for z in np.linspace(2.97,18.34,22):
            A=cut(BT,z,2);D=cut(VT,z,2)
            E=D[abs(D.mean(axis=1)[:,0]-PX)<11.9]
            assert len(E)>23 and not segment_cross(A,E),(n,z)
            for Y in np.linspace(y-13.42,y+13.39,25):
                a=line(A[:,:,::-1],Y);b=line(E[:,:,::-1],Y)
                assert len(a)==4 and len(b)==2 and a[1]<b[0]<b[-1]<a[2],(n,z,Y,a,b)
                out.extend((b[0]-a[1],a[2]-b[-1]));dcs+=1
        for x in np.linspace(PX-24.8,PX-16.82,15):
            for Y in np.linspace(y-7.719,y+7.725,13):
                A=bl.hits((x,Y),1.2,20.1)
                D=VT0.hits((x,Y),18.9,21.97)
                assert len(A)>=2 and len(D)>=2 and .03<D[0]-A[-1]<.187,(n,x,Y,A,D)
                loop.append(float(D[0]-A[-1]))
        assert len(loop)==195 and min(out)>4.3
        tethers.append(dict(pair=n,real_reopened_thread_passes=dcs,tether_true_slot_minimum_skin_clearance_mm=min(out),
             return_next_to_oak_rows=len(loop),return_oak_face_spacing_mm=[min(loop),max(loop)]))
    contact=[]
    for Y in (-127.,127.):
        vv,f,uv=footstrip(Y);T=Columns(authored((vv,f,uv)),7.1)
        for x in np.linspace(-435.21,-97.32,48):
            P=T.hits((x,Y+.01),-.02,3.1);K=di.hits((x,Y+.01),-281.,.155)
            A=bl.hits((x,Y+.01),1.2,20.5)
            assert len(P)>=2 and len(K)>=2 and len(A)>=2 and abs(P[0]-K[-1])<.007 and P[-1]>A[0]+.28,(x,Y,P,K,A)
            contact.append(float(P[-1]-A[0]))
    for x in np.linspace(-612.,-245.,32):
        for y in np.linspace(-107.,106.,25):
            # A genuine eyelet has no oak deck in this vertical column.
            # Solid deck spacing is measured outside those already tested holes.
            if abs(x-PX)<16.9 and min(abs(y-q) for q in PY)<24.6:continue
            h=bl.hits((x+.012,y+.039),.6,22.0);m=ma.hits((x+.012,y+.039),18.,265.)
            assert len(h)>=2 and len(m)>=2 and 1.72<m[0]-h[-1]<4.35,(x,y,h,m)
            beds.append(float(m[0]-h[-1]))
    assert len(beds)>748
    # Bounding fixtures establish separation in this specific model, not a
    # real-world entrapping-gap or ground clearance test of a consumer device.
    bedmax=stage_mattress()[0][:,0].max()
    side=min(v[:,0].min() for n,(v,T) in Q.items() if n.startswith("Rise_") or "true_blind_bore_post" in n)
    assert side>bedmax+46.3,(side,bedmax)
    assert 50.<side-bedmax<73.,(side,bedmax)
    v=np.vstack([v for v,T in Q.values()]);size=np.ptp(v,axis=0)
    assert np.all(abs(size-np.array((736.31,326.,449.02)))<.22),(size,)
    return dict(neutral_world_bounds_mm=size.tolist(),geometric_rise_pose_mm=RISE,through_tether_witnesses=tethers,
         twin_guide_fit=lift,continuous_palm_overmould_geometry_probes=len(skin),palm_skin_radial_cover_mm=[min(skin),max(skin)],actual_base_pad_floor_connection_checks=len(contact),
         mattress_slice_over_digital_oak_proof_columns=len(beds),local_stage_board_mattress_clearance_mm=[min(beds),max(beds)],
         stage_visual_upper_body_to_one_bedding_edge_separation_mm=float(side-bedmax),
         note="Computer visualization only. Not a protective guard, real assembly, medical advice, sizing, load or entrapment certification.")
def fit_check(H,K,center,n,q,z):
    cc=K[np.linalg.norm(K.mean(axis=1)-center,axis=1)<30.2]
    assert len(cc)>=60,(n,q,z,len(cc))
    return gaps(H,cc,center,86,.738,3.88,"twin guide wall around actual swept stem",(n,q,z),outer=True)
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==20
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
    result=dict(asset=ASSET,format=mode,objects=A,bedside_grip_and_anchor_digital_witnesses=prove(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H266 AUDIT PASS",mode,raw,flush=True)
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
        frame=woven("Stage only / warm dark walnut platform edge",(.148,.097,.063),.602,.0,"wood")
        mat=woven("Stage only / quiet oatmeal mattress edge fabric",(.394,.285,.201),.846,.24,"linen")
        hem=woven("Stage only / muted flax seam in relief",(.288,.216,.159),.821,.17,"shirt")
        P.append(obj("Stage only / cutaway ordinary bed platform",stage_bed(),[frame]))
        P.append(obj("Stage only / simple ordinary bed mattress sample",stage_mattress(),[mat]))
        P.append(obj("Stage only / cutaway perimeter piping",stage_hem(),[hem]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,0.,-.283 if view=="use" else -.000126))
    stage=bpy.data.materials.new("Stage only / dark cacao and wine felt")
    stage.diffuse_color=(.026,.017,.019,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.028,.017,.021,1.);p.inputs["Roughness"].default_value=.884
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=921.;b.inputs["Strength"].default_value=.169;b.inputs["Distance"].default_value=.000132
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    light=(
        ("Warm lateral window for matte shaft and oak",(-.76,-.98,1.29),139.,.467,.694,(1.,.952,.878)),
        ("Soft amber neck rim",(.61,.48,.92),102.,.358,.456,(1.,.884,.770)),
        ("Dim tempered grip highlight",(.48,-.64,.49),30.,.292,.417,(.861,.925,1.)),
        ("Subtle low woven tether edge",(-.39,-.33,.237),17.,.221,.289,(1.,.946,.868)),
    )
    target=(-.188,0.,.202)
    for name,(x,y,z),e,w,h,col in light:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="back" else y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / dim warm open-bedroom return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.439,.389,.418,1.);p.inputs["Strength"].default_value=.102
    d=bpy.data.cameras.new("Quiet Rise / short bed-side grip and integral back board");d.type="ORTHO";d.clip_start=.002;d.clip_end=18.
    o=bpy.data.objects.new("Quiet Rise / short bed-side grip and integral back board",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.568,-1.18,.803);aim(o,(-.30,.0,.22));framed(o,parts,aspect)
    elif view=="raised":
        o.location=(.47,.956,.81);aim(o,(-.315,.0,.253));framed(o,parts,aspect)
    elif view=="use":
        o.location=(1.13,-1.59,1.047);aim(o,(-.49,.0,.146));framed(o,parts+P,aspect)
    elif view=="back":
        o.location=(-1.08,.973,.729);aim(o,(-.31,.0,.202));framed(o,parts,aspect)
    elif view=="anchor":
        C=np.asarray((-.55,.0,.023));o.location=Vector(tuple(C+(.226,-.342,.648)));aim(o,C);d.ortho_scale=.373
    else:
        C=np.asarray((.034,.0,.362));o.location=Vector(tuple(C+(.274,-.42,.257)));aim(o,C);d.ortho_scale=.389
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.53
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H266 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","anchor","raised","back"),nargs="?")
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
