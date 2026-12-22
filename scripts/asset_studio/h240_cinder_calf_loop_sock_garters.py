"""H240 Cinder: original pair of calf-loop sock garters with slide-lock keyhole clasps.
Functional references only; no copied vendor layout, marks, or geometry:
https://www.brooksbrothers.com/elastic-sock-garters/MB01098.html
https://sockdreams.com/collections/sock-garters/products/classic-sock-garters
Warm mulberry woven elastic, saddle tabs and matte antique champagne metal.
One garment button is locked; the other is drawn back at the keyhole entrance.
No sock, wearer, reference or calibration piece is exported.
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

ASSET="H240";STEM="h240-cinder-calf-loop-sock-garters";M=.001;TAU=math.tau
FRAMES={-1:(np.array((-70.,12.,0.)),-.303),1:(np.array((65.,3.,0.)),.244)}
LOCK=-88.4;ENTRY=-71.5;CAP=4.30;STEM_R=1.65;CAP_Z=7.40;OPEN_Z=3.14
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

def cord(path,r,closed=False,N=9):
    p=np.asarray(path);n=len(p)
    d=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    if not closed:d[0]=unit(p[1]-p[0]);d[-1]=unit(p[-1]-p[-2])
    cross=unit(np.cross(d,(0.,1.,0.)))
    fallback=np.linalg.norm(cross,axis=-1)<.20
    cross[fallback]=unit(np.cross(d[fallback],(0.,0.,1.)))
    C=unit(np.cross(d,cross))
    a=np.arange(N)*TAU/N
    Q=p[:,None,:]+r*(cross[:,None,:]*np.cos(a)[None,:,None]+C[:,None,:]*np.sin(a)[None,:,None])
    v=Q.reshape(-1,3);f=[]
    for j in range(n if closed else n-1):f.extend(rows(j*N,((j+1)%n)*N,N))
    if not closed:f.extend((tuple(range(N)),tuple(range(n*N-1,(n-1)*N-1,-1))))
    return data(v,f)



def rows(a,b,n):return [(a+i,b+i,b+(i+1)%n,a+(i+1)%n) for i in range(n)]

def _r(k):return -1 if k<0 else 1
def prefix(k):return "Left_" if k<0 else "Right_"
def move(k,p,inv=False):
    t,a=FRAMES[k];c,s=np.cos(a),np.sin(a);r=np.array(((c,-s,0),(s,c,0),(0,0,1)))
    return (np.asarray(p)-t)@r if inv else np.asarray(p)@r.T+t

def belt():
    a=np.arange(256)*TAU/256.;b=np.arange(24)*TAU/24.
    ca,sa=np.cos(a),np.sin(a);cb,sb=np.cos(b),np.sin(b)
    w=1.08+.081*np.sin(3*a-.35)
    O=stack(50.85*ca,39.8*sa,11.35+.92*np.sin(a+.43)+.57*np.cos(2*a))
    N=unit(stack(ca/50.85,sa/39.8,0.))
    round_x=np.sign(cb)*np.abs(cb)**.57
    round_z=np.sign(sb)*np.abs(sb)**.42
    Q=O[:,None,:]+N[:,None,:]*(w[:,None]*round_x[None,:])[:,:,None]
    Q[:,:,2]+=(10.17+.30*np.sin(2*a))[:,None]*round_z[None,:]
    v=Q.reshape(-1,3);f=[]
    ids=[]
    for j in range(len(a)):
        f+=rows(j*len(b),((j+1)%len(a))*len(b),len(b))
        ids.extend(1 if abs(sb[k]+sb[(k+1)%len(b)])*.5>.89 else 0 for k in range(len(b)))
    uv=stack((np.arange(len(a))[:,None]*1./64.+np.zeros_like(b)).ravel(),
             np.tile((Q[0,:,2]-O[0,2])/21.+.5,len(a)))
    return (*data(v,f),uv),ids

def y_tongue(k):
    final=LOCK if k<0 else ENTRY
    yp=np.linspace(final-6.50,-38.5,117)
    z=cubic(yp,[final-6.50,final,final+4.,-57.,-43.,-38.5],
        [2.15,2.15,2.33,3.37,9.40,13.66] if k<0 else [.89,1.07,1.27,3.54,9.49,13.66])
    w=cubic(yp,[final-6.5,final-5.8,final-2.5,final+7.5,-48.,-38.5],
            [1.78,3.72,5.00,5.49,7.15,7.5])
    a=TAU*np.arange(32)/32.;ca=np.cos(a);sa=np.sin(a)
    xx=np.sign(ca)*abs(ca)**.43
    zz=np.sign(sa)*abs(sa)**.46
    v=stack(w[:,None]*xx,yp[:,None]+0.*xx,z[:,None]+.90*zz).reshape(-1,3)
    f=[]
    for j in range(len(yp)-1):f+=rows(j*32,(j+1)*32,32)
    f.extend((tuple(range(31,-1,-1)),tuple(range(len(v)-32,len(v)))))
    return data(v,f)

def holewid(y):
    return cubic(y,[-94.,-93.85,-93.3,-92.25,-90.3,-86.8,-82.1,-79.1,-77.25,-75.11,-72.9,-71.5,-69.3,-67.2,-65.6,-65.16,-65.],
       [0.,.74,1.59,2.19,2.55,2.49,2.41,2.56,2.79,4.28,5.54,5.65,5.16,3.90,2.,.91,0.])
def outwid(y):
    return cubic(y,[-98.7,-98.4,-96.5,-93.2,-89.9,-86.1,-79.7,-75.4,-71.6,-64.2,-56.6,-47.,-45.9,-45.7],
       [0.,2.12,4.10,5.06,5.44,5.42,5.68,6.81,7.36,7.22,6.33,4.41,1.65,0.])
def surface_z(y):
    y=np.asarray(y)
    return 5.84+2.86*S((y+63.)/17.0)

def plate():
    a=np.arange(256)*TAU/256.;sa,ca=np.sin(a),np.cos(a)
    iy=-79.5+14.5*ca;ix=np.sign(sa)*holewid(iy)
    oy=-72.2+26.5*ca;ox=np.sign(sa)*outwid(oy)
    I=stack(ix,iy);O=stack(ox,oy)
    # Profile walks around metal cross-section: real cut wall and perimeter
    # followed by edge-breaks, broad faces and underside.
    blend=((.0,-.46),(.009,-.623),(.037,-.70),(.948,-.70),(.985,-.603),(1.,-.45),
           (1.,.45),(.985,.603),(.948,.70),(.038,.70),(.010,.624),(0.,.46))
    v=[];f=[]
    for u,dz in blend:
        X=I*(1.-u)+O*u
        v.extend(stack(X[:,0],X[:,1],surface_z(X[:,1])+dz))
    for j in range(len(blend)):f+=rows(j*len(a),((j+1)%len(blend))*len(a),len(a))
    return data(v,f)

def spun(cy,sections,N=64):
    a=TAU*np.arange(N)/N;n=len(sections);v=[];f=[]
    for r,z in sections:v.extend(stack(r*np.cos(a),cy+r*np.sin(a),z))
    for j in range(n-1):f+=rows(j*N,(j+1)*N,N)
    f.extend((tuple(range(N)),tuple(range(n*N-1,(n-1)*N-1,-1))))
    return data(v,f)

def stud(k):
    cy=LOCK if k<0 else ENTRY
    if k<0:
        s=[(2.71,2.77),(3.04,3.01),(3.04,3.25),(2.67,3.41),(2.02,3.55),(1.7,3.78),
           (STEM_R,4.07),(STEM_R,7.12),(1.72,7.28),(2.01,7.36)]
    else:
        s=[(2.57,1.50),(2.90,1.64),(2.90,1.88),(2.64,2.05),(2.01,2.19),(1.70,2.39),
           (STEM_R,2.64),(STEM_R,2.93),(1.72,3.05),(2.01,3.10)]
    return spun(cy,s)

def head(k,offset=0.):
    cy=(LOCK if k<0 else ENTRY)+offset
    z=(CAP_Z if k<0 else OPEN_Z)
    profile=((2.02,0.),(3.74,.015),(4.07,.093),(4.24,.216),(CAP,.456),
      (4.28,.776),(4.13,1.051),(3.84,1.274),(3.44,1.438),(2.79,1.536),(1.71,1.571),(.55,1.581))
    return spun(cy,[(r,z+dz) for r,dz in profile])

def anchor():
    return spun(-49.0,((1.30,5.22),(1.41,5.56),(1.41,8.60),(1.75,8.81),(2.61,8.83),
              (2.81,8.98),(2.76,9.25),(2.42,9.48),(1.62,9.63),(.48,9.68)))

def saddle():
    # A shaped sewn-on reinforcement against the outside of each calf band.
    X=np.linspace(-9.2,9.2,73);t=np.arange(28)*TAU/28.;u=np.cos(t);v=np.sin(t)
    yc=-40.88+.00682*X*X
    e=np.sqrt(np.maximum(.014,1.-(X/9.36)**4))
    H=7.33*e
    Q=stack(X[:,None]+0.*u,yc[:,None]+.979*e[:,None]*np.sign(u)*abs(u)**.56,
       11.19+H[:,None]*np.sign(v)*abs(v)**.33)
    f=[]
    for j in range(len(X)-1):f+=rows(j*len(t),(j+1)*len(t),len(t))
    f.extend((tuple(range(len(t))),tuple(range(len(Q.reshape(-1,3))-1,(len(X)-1)*len(t)-1,-1))))
    return data(Q.reshape(-1,3),f)

def stitching(k):
    p=[]
    for i in range(-4,5):
        x=i*1.64
        for z in (5.49,16.99):
            X=x+np.linspace(-.54,.54,8);t=np.linspace(0.,1.,8)
            Y=-41.80+.00682*X*X-.25*np.sin(np.pi*t)
            p.append(cord(stack(X,Y,z+np.sin(np.pi*t)*.08),.112,N=9))
    y=(LOCK if k<0 else ENTRY)+3.86
    Z=3.22 if k<0 else 2.15
    for i in range(-3,4):
        X=i*1.04+np.linspace(-.31,.31,8)
        p.append(cord(stack(X,y+0.*X,Z+.144*np.sin(np.linspace(0.,np.pi,8))),.106,N=9))
    return concat(p)

MATS={
    "weave":("Cinder / cinnamon-plum elastic jacquard",(.235,.068,.084),.79,.21,"weave"),
    "edge":("Cinder / dried-cranberry knitted selvedge",(.125,.032,.043),.87,.19,"band"),
    "tab":("Cinder / clear-wax saddle calfskin",(.190,.077,.036),.67,.08,"leather"),
    "stitch":("Cinder / unbleached flax gimp",(.376,.219,.139),.88,.12,"core"),
    "metal":("Cinder / champagne oxide brushed brass",(.487,.306,.171),.35,.0,"metal"),
    "darkmetal":("Cinder / bronze shank",(.245,.131,.074),.38,.0,"shadow"),
    "pad":("Cinder / softened burnt-sienna grip",(.137,.036,.027),.79,.10,"pad"),
}
def design():
    for k in (-1,1):
        G,ids=belt()
        for name,mat,g,mi in (
            ("Closed_knitted_calf_band","weave",G,ids),
            ("Curved_saddle_reinforcement","tab",saddle(),None),
            ("Rolled_button_tether","tab",y_tongue(k),None),
            ("Woven_lockstitch","stitch",stitching(k),None),
            ("Rounded_keyhole_retainer","metal",plate(),None),
            ("Bearing_shank","darkmetal",stud(k),None),
            ("Through_staked_plate_rivet","metal",anchor(),None),
            ("Soft_mushroom_grip","pad",head(k),None),
        ):
            v,f=g[:2];uv=g[2] if len(g)>2 else stack((v[:,0]+31.)/24.,(v[:,1]+101.)/24.)
            yield prefix(k)+name, mat, (move(k,v),f,uv),mi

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
    rng=np.random.default_rng(240+len(k))
    u=(U*(41 if k=="weave" else 56))%1.
    v=(V*(42 if k=="weave" else 58))%1.
    tint=.065*np.cos(TAU*U*9)+.032*np.sin(TAU*(6*V+9*U))
    yarn=.070*np.cos(TAU*u)*np.cos(TAU*v)+.043*np.sin(TAU*(u+v)/2.)
    short=.016*np.cos(TAU*(141*U-231*V))
    ff=tint+yarn+short+.022*rng.standard_normal(U.shape)
    if k=="leather":ff=.49*ff+.045*np.sin(TAU*(203*U+207*V))*np.cos(TAU*(141*U+211*V))
    c=np.asarray(c);I=img(n+" / calf-band warp, softened saddle and grip",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=2560.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.29 if k in ("weave","band","core") else .19
    bump.inputs["Distance"].default_value=.000168
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Cinder elastic, tab grain and fittings UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Paired below-knee sock garters; one keyhole locked and one in a low extraction position, without socks or any wearer."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["edge"]] if k=="weave" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="weave":o["construction"]="A seamless elastic calf circle, knitted selvedges and soft rolled edge; no wearer."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H240 BUILD COMPLETE",out,flush=True)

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


def call(tree,p,d,length):
    hit,_,_,_=tree.ray_cast(Vector(tuple(p)),Vector(tuple(d)),length)
    return None if hit is None else np.array(tuple(hit))

def inspect_fit(Q,k):
    name=prefix(k)
    _,band=Q[name+"Closed_knitted_calf_band"]
    _,P=Q[name+"Rounded_keyhole_retainer"]
    _,C=Q[name+"Soft_mushroom_grip"]
    _,J=Q[name+"Through_staked_plate_rivet"]
    _,L=Q[name+"Rolled_button_tether"]
    _,D=Q[name+"Bearing_shank"]
    _,B=Q[name+"Curved_saddle_reinforcement"]
    aa=np.arange(144)*TAU/144.
    sub=[];th=[]
    for t in aa:
        d=(np.cos(t),np.sin(t),0.)
        q=call(band,(0.,0.,11.25),d,61.)
        r=call(band,(65*d[0],65*d[1],11.25),tuple(-j for j in d),38.)
        assert q is not None and r is not None,("true calf aperture",k,t)
        sub.append(q);th.append(float(np.linalg.norm(r-q)))
    lens=np.array(sub)
    circ=float(np.linalg.norm(np.roll(lens,-1,axis=0)-lens,axis=1).sum())
    assert 276.<circ<289. and 1.80<min(th)<max(th)<2.53,(circ,min(th),max(th))
    assert 76.<np.ptp(lens[:,1])<80.0 and 98.2<np.ptp(lens[:,0])<101.0
    for x in np.arange(-20.,21.,5.):
        for y in (-18.,0.,18.):
            assert call(band,(x,y,29),(0,0,-1),34.) is None,("Occluded band",x,y)
    def free(y,r):
        return sum(call(P,(r*np.cos(t),y+r*np.sin(t),15.),(0,0,-1),14.) is None
                   for t in np.arange(96)*TAU/96.)
    assert free(ENTRY,CAP+.20)==96,("button entry",k,free(ENTRY,CAP+.20))
    lane=[free(y,STEM_R+.25) for y in np.linspace(LOCK,ENTRY,17)]
    assert min(lane)==96,("sliding clearance",k,lane)
    blocked=96-free(LOCK,CAP-.05)
    assert blocked>=28,("retaining shoulder blocked directions",k,blocked)
    cy=LOCK if k<0 else ENTRY
    shr=call(D,(6.,cy,5.71 if k<0 else 2.80),(-1,0,0),9.)
    edge=call(C,(7.,cy,CAP_Z+.47 if k<0 else OPEN_Z+.47),(-1,0,0),10.)
    assert shr is not None and abs(shr[0]-STEM_R)<.044,(k,shr)
    assert edge is not None and abs(edge[0]-CAP)<.048,(k,edge)
    # Stake spans both the clasp plate and complete leather tether. It should
    # not merely float on top of the retainer.
    jy=-49.
    jz=call(J,(0.,jy,16.),(0,0,-1),14.)
    jb=call(J,(0.,jy,-1.),(0,0,1),14.)
    p_top=call(P,(0.,jy,16.),(0,0,-1),14.)
    l_top=call(L,(0.,jy,16.),(0,0,-1),14.)
    l_under=call(L,(0.,jy,-2.),(0,0,1),15.)
    assert all(i is not None for i in (jz,jb,p_top,l_top,l_under))
    assert jz[2]-p_top[2]>.15 and l_top[2]-jb[2]>.7 and l_top[2]>l_under[2]
    assert l_top[2]>=p_top[2]-3.2,("plate not seated close to tether",p_top,l_top)
    reinforce=call(B,(0,-50,11), (0,1,0),15.)
    strap=call(band,(0,-50,11), (0,1,0),15.)
    assert reinforce is not None and strap is not None and .35<strap[1]-reinforce[1]<1.8
    if k<0:
        g=[]
        for x in (-3.58,-3.25,-2.91,2.91,3.25,3.58):
            p=call(P,(x,LOCK,13.),(0,0,-1),10.)
            h=call(C,(x,LOCK,5.90),(0,0,1),5.)
            assert h is not None and p is not None,("hosier gap probe",k,x,p,h)
            g.append(float(h[2]-p[2]))
        assert min(g)>.78 and max(g)<1.14,(g,"space for unmodelled compressed fabric")
    else:
        vv=Q[name+"Soft_mushroom_grip"][0]
        under=surface_z(cy)-.70-float(vv[:,2].max())
        assert .32<under<.61,("entry button staged under genuine machined port",under)
        g=[float(under)]
    return dict(calf_oval_inner_circumference_mm=circ,sidewall_mm=[min(th),max(th)],
       entry_compass_aperture=96,slide_17_positions_each_with_96_perimeter_clearance_probes=lane,
       retaining_shoulder_blocked_probe_count=blocked,head_true_diameter_mm=float(edge[0]*2.),
       shank_true_diameter_mm=float(shr[0]*2.),material_accepting_gap_mm=[min(g),max(g)],
       anchor_rivet_reaches_plate_and_leather=True)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"version":bpy.app.version_string,"mesh":{}}
    design_map={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(design_map)==16
    for o in mesh:
        name=o.name.split(".")[0];k=design_map[name];i=-1 if name.startswith("Left_") else 1
        v=move(i,np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.,True)
        f=[tuple(q.vertices) for q in o.data.polygons]
        t=topology(v,f);V=vol(v,f)
        assert t==0 and V>(.25 if k=="stitch" else 1.) and np.isfinite(v).all(),(name,t,V)
        assert o.data.uv_layers and len(o.data.materials)==(2 if k=="weave" else 1),(name,"UV/material")
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
        r["mesh"][name]={"vertices":len(v),"faces":len(f),"bad_edges":t,"positive_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["fit"]={prefix(k)[:-1]:inspect_fit(Q,k) for k in (-1,1)}
    raw=json.dumps(r,indent=2,allow_nan=False);p=out/f"audit-{mode}.json"
    if not p.exists():p.write_text(raw+"\n",encoding="utf8")
    print("H240 AUDIT PASS",mode,raw,flush=True)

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
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00056-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / soft smoked blackberry dressing surface")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.020,.015,.012,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.217,-.334,.298),16.3,.156,.231,(1.,.934,.866)),
        ("Fine rear rim",(.223,.185,.241),13.7,.120,.252,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.259,-.146,.133),4.1,.092,.162,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.017,.011))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Cinder / calf-loop garment-support portrait")
    o=bpy.data.objects.new("Cinder / calf-loop garment-support portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="entry":
        C=move(1,(0.,-72.6,5.7))*M;C[2]+=.00056-z
        o.location=Vector(tuple(C+(.037,-.065,.054)));aim(o,C);d.ortho_scale=.086
    elif view=="rim":
        C=move(-1,(1.9,-87.,5.2))*M;C[2]+=.00056-z
        o.location=Vector(tuple(C+(-.049,-.109,.034)));aim(o,C);d.ortho_scale=.062
    elif view=="hero":
        o.location=(.178,-.295,.487);aim(o,(0.,-.027,.009));framed(o,parts,size)
    elif view=="back":
        o.location=(-.156,.198,.405);aim(o,(0.,-.022,.010));framed(o,parts,size)
    else:
        C=move(-1,(.1,-79.9,5.7))*M;C[2]+=.00056-z
        o.location=Vector(tuple(C+(-.033,-.053,.098)));aim(o,C);d.ortho_scale=.096
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.62
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H240 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","entry","rim"),nargs="?")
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
