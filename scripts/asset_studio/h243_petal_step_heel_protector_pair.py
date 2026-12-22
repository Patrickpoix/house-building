"""H243 Petal Step: original two-piece heel-tip load-spreading cap pair.
Function references, not copied product geometry:
https://gogoheel.com/heel-stoppers/
https://cleanheels.co.uk/collections/products/products/clear-heel-stoppers
Toasted apricot fitted upper, split herringbone footing, low chamfered collar.
Shelf-closeups show one upright cap and a gravity-balanced turned cap. The
optional use image adds a removable studio-only shoe heel and arch. The model
illustrates geometry and fit; it is not a safety or slip-resistance rating.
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

ASSET="H243";STEM="h243-petal-step-heel-protector-pair";M=.001;TAU=math.tau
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

PREFIX={0:"Upright",1:"Turned"}
CENTER0=np.array((-18.12,-3.75,0.))
YAW=(.138,-.232)
GRIP_DEG=np.asarray((2.,58.,122.,183.,242.,304.))*np.pi/180.
N=192
AA=np.arange(N)*TAU/N

def superxy(a,x,y,n):
    ca=np.cos(a);sa=np.sin(a)
    return stack(x*np.sign(ca)*abs(ca)**(2./n),y*np.sign(sa)*abs(sa)**(2./n))

def hull_mesh(rings,uvs,mi):
    f=[];per=[]
    n=len(rings[0]);v=np.vstack(rings)
    for i in range(len(rings)-1):
        f+=rows(i*n,(i+1)*n,n)
        per.extend([mi[i]]*n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    per.extend((mi[0],mi[-1]))
    return (*data(v,f),np.vstack(uvs)),per

SHELL=(
    (1.22,1.15,2.50,3.12,0.,1),(9.73,9.16,2.50,3.12,0.,1),
    (10.69,9.85,2.50,3.12,0.,1),(10.77,9.94,2.55,3.12,0.,1),
    (10.88,10.09,2.65,3.14,0.,1),(11.0,10.18,2.71,3.15,0.,1),
    (12.31,11.31,2.79,3.21,0.,1),(13.25,12.20,2.86,3.24,0.,1),
    (13.65,12.58,3.07,3.22,0.,1),(13.80,12.72,3.38,3.23,0.,1),
    (13.75,12.67,3.77,3.20,0.,1),(13.54,12.52,4.12,3.10,0.,0),
    (12.77,11.92,4.51,3.00,0.,0),(11.56,10.86,4.91,2.92,0.,0),
    (10.20,9.63,5.42,2.85,0.,0),(8.87,8.34,6.17,2.72,0.,0),
    (7.72,7.27,7.21,2.62,0.,0),(7.08,6.62,8.42,2.54,0.,0),
    (6.77,6.29,10.04,2.47,0.,0),(6.59,6.10,12.14,2.43,0.,0),
    (6.57,6.10,14.01,2.40,0.,0),(6.65,6.17,15.09,2.38,0.,0),
    (6.72,6.24,15.73,2.36,0.,0),(6.66,6.16,16.18,2.33,0.,0),
    (6.48,5.97,16.53,2.30,0.,0),(6.22,5.71,16.76,2.29,0.,0),
    (5.94,5.43,16.80,2.30,0.,0),(5.68,5.16,16.72,2.31,0.,0),
    (5.47,4.96,16.54,2.33,0.,0),(5.33,4.83,16.27,2.36,0.,0),
    (5.28,4.79,15.85,2.38,0.,0),(5.27,4.79,15.28,2.40,.020,0),
    (5.26,4.79,14.67,2.40,.063,0),(5.22,4.76,14.28,2.40,.143,0),
    (5.17,4.72,13.94,2.40,.330,0),(5.13,4.69,13.71,2.40,.410,0),
    (5.15,4.70,13.48,2.40,.350,0),(5.21,4.73,13.20,2.40,.158,0),
    (5.25,4.76,12.68,2.40,.014,0),(5.28,4.78,11.62,2.40,0.,0),
    (5.25,4.77,10.55,2.40,.016,0),(5.21,4.73,9.87,2.40,.138,0),
    (5.18,4.69,9.57,2.40,.309,0),(5.15,4.66,9.32,2.40,.399,0),
    (5.17,4.68,9.05,2.40,.322,0),(5.21,4.72,8.60,2.40,.139,0),
    (5.23,4.75,8.12,2.40,.000,0),(5.19,4.74,7.10,2.40,0.,0),
    (5.11,4.67,6.25,2.40,0.,0),(5.04,4.60,5.55,2.40,0.,0),
    (4.96,4.55,5.10,2.38,0.,0),(4.82,4.44,4.77,2.38,0.,0),
    (4.62,4.23,4.57,2.38,0.,0),(4.32,3.96,4.48,2.38,0.,0),
    (3.82,3.49,4.45,2.38,0.,0),(2.04,1.91,4.45,2.38,0.,0),
    (.75,.668,4.45,2.38,0.,0),
)
def mould():
    v=[];uv=[];mi=[]
    lobes=np.zeros_like(AA)
    for ang in GRIP_DEG:
        lobes+=np.exp(-(np.angle(np.exp(1j*(AA-ang)))/.203)**2)
    for x,y,z,n,g,k in SHELL:
        q=superxy(AA,x,y,n)
        if g>0:q-=unit(q)*g*lobes[:,None]
        v.append(stack(q[:,0],q[:,1],0.*AA+z))
        uv.append(stack(q[:,0]/19.1+.5,q[:,1]/19.1+.5+z/17.))
        mi.append(k)
    return hull_mesh(v,uv,mi)
def ground_v(s):
    p=superxy(AA,13.43*s,12.36*s,3.23);x=p[:,0];y=p[:,1]
    # Actual herringbone underfoot: shallow recessed grooves, not a flat bump decal.
    wave=np.cos(TAU*(y+.474*np.sqrt(x*x+.58))/3.44)
    cut=.535*S((wave-.41)/.36)*S((s-.10)/.18)*S((.978-s)/.088)
    tilt=.47*S((s-.918)/.078)
    return stack(x,y,.046+cut+tilt)
def outsole():
    v=[];uv=[];mi=[]
    for s in np.linspace(.045,.968,82):
        g=ground_v(s);v.append(g);uv.append(stack(g[:,0]/27.,g[:,1]/26.));mi.append(0)
    p=(
        (1.000,.606),(1.009,.86),(1.011,1.15),(1.006,1.54),(1.000,1.92),
        (.984,2.25),(.956,2.49),(.917,2.66),(.885,2.71),(.854,2.69),
        (.833,2.61),(.810,2.51),(.758,2.50),(.606,2.50),(.432,2.50),(.207,2.50),(.055,2.50),
    )
    for s,z in p:
        g=superxy(AA,13.43*s,12.36*s,3.23);v.append(stack(g[:,0],g[:,1],0.*AA+z))
        uv.append(stack(g[:,0]/27.,g[:,1]/26.));mi.append(0)
    return hull_mesh(v,uv,mi)[0]
G0=mould();G1=outsole()
LOC=np.vstack((G0[0][0],G1[0]))
def roll(a):
    c=np.cos(a);s=np.sin(a)
    return np.array(((1.,0.,0.),(0.,c,-s),(0.,s,c)))
def supported(x):
    P=LOC@roll(x).T
    a=float(P[LOC[:,2]<5.2,2].min());b=float(P[LOC[:,2]>13.7,2].min())
    return a-b
def rest_angle():
    a=np.radians(99.);b=np.radians(122.)
    assert supported(a)<0<supported(b)
    for _ in range(27):
        c=.5*(a+b)
        if supported(c)<0:a=c
        else:b=c
    return .5*(a+b)
def yaw(a):
    c=np.cos(a);s=np.sin(a)
    return np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
ROL=rest_angle()
FR={
    0:(yaw(YAW[0]),CENTER0),
    1:(yaw(YAW[1])@roll(ROL),np.array((19.16,3.13,-float((LOC@roll(ROL).T)[:,2].min())+.046)))
}
def move(k,p,inv=False):
    R,t=FR[k]
    if inv:return (np.asarray(p)-t)@R
    return np.asarray(p)@R.T+t

MATS={
  "body":("Petal Step / lightly transparent toasted-apricot TPU",(.372,.132,.059),.354,.0,"body"),
  "lip":("Petal Step / darker cast-in caramel shoulder",(.236,.086,.037),.442,.0,"lip"),
  "rubber":("Petal Step / soot-walnut herringbone tread",(.074,.042,.033),.762,.0,"tread"),
}
def design():
    for k in (0,1):
        for n,ma,g,id in (("_Blind_heel_socket_and_load_flange","body",G0[0],G0[1]),("_Herringbone_mortised_footing","rubber",G1,None)):
            v,f,uv=g
            yield PREFIX[k]+n,ma,(move(k,v),f,uv),id

def shoe_shank():
    # Optional removable studio measure. The lower sleeve is a real fitted
    # witness; the upper curves represent only a heel and neighbouring sole.
    z=np.linspace(4.46,71.,178)
    ax=cubic(z,[4.46,4.93,6.6,11.4,17.3,23.4,35.1,48.4,60.8,71.],[3.80,4.34,4.78,4.86,4.91,5.03,5.80,7.28,10.92,15.04])
    ay=cubic(z,[4.46,4.93,6.6,11.4,17.3,23.4,35.1,48.4,60.8,71.],[3.57,4.02,4.42,4.44,4.48,4.57,5.30,7.18,9.49,12.09])
    dy=cubic(z,[4.46,17.65,25.,40.,54.1,67.,71.],[0.,0.,.73,2.41,5.15,7.12,8.06])
    g=[];uv=[]
    for t,x,y,p in zip(z,ax,ay,dy):
        q=superxy(AA,x,y,2.39);g.append(stack(q[:,0],q[:,1]+p,0.*AA+t))
        uv.append(stack(q[:,0]/17.,q[:,1]/15.+t/82.))
    g=hull_mesh(g,uv,[0 for _ in z])[0]
    return move(0,g[0]),g[1],g[2]
def shoe_sole():
    q=np.linspace(-91.4,23.9,165)
    w=cubic(q,[-91.4,-87.,-72.5,-53.8,-41.3,-25.3,-8.2,7.6,17.0,22.0,23.9],
       [4.31,13.4,22.4,25.1,21.4,15.7,14.9,15.2,12.0,8.2,4.05])
    z=cubic(q,[-91.4,-73.4,-61.8,-48.2,-32.1,-15.7,0.,14.1,23.9],
       [6.41,2.38,3.12,16.36,34.8,54.9,65.1,69.7,72.2])
    g=[];uv=[]
    ca=np.cos(AA);sa=np.sin(AA)
    for t,x,h in zip(q,w,z):
        P=stack(x*np.sign(ca)*abs(ca)**.55,0.*AA+t,h+2.3*np.sign(sa)*abs(sa)**.59)
        g.append(P);uv.append(stack(P[:,0]/39.,P[:,1]/74.))
    r=hull_mesh(g,uv,[0 for _ in q])[0]
    return move(0,r[0]),r[1],r[2]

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
    rng=np.random.default_rng(246+len(k))
    micro=.010*rng.standard_normal(U.shape)+.019*np.cos(TAU*(U*19.+V*21.))*np.sin(TAU*V*16.)
    if k=="body":
        p.inputs["Transmission Weight"].default_value=.192
        p.inputs["IOR"].default_value=1.448
        p.inputs["Coat Weight"].default_value=.22
        p.inputs["Coat Roughness"].default_value=.30
        micro*=.736
    elif k=="tread":
        micro+=.048*np.cos(TAU*U*61.)*np.cos(TAU*V*62.)
    else:
        micro+=.025*np.sin(TAU*(U*7.+V*16.))
    c=np.asarray(c)
    I=img(n+" / original lightly textured molded material",c[None,None,:]*(1.+micro[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4820.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.17 if k=="tread" else .075
    bump.inputs["Distance"].default_value=.000035
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Normalized closed TPU and molded traction UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Matched heel-tip load-spreading cap pair; blind socket and interlocking foot, with one naturally turned display pose."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["lip"]] if k=="body" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="body":o["construction"]="Rounded TPU blind heel socket with two six-pad gripping rows and a broad lower contact skirt."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H243 BUILD COMPLETE",out,flush=True)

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
    hit,_,_,_=Q.ray_cast(Vector(tuple(p)),Vector(tuple(d)),L)
    return None if hit is None else np.asarray(tuple(hit),dtype=float)

def fit(Q,k):
    name=PREFIX[k]
    v,B=Q[name+"_Blind_heel_socket_and_load_flange"]
    vp,T=Q[name+"_Herringbone_mortised_footing"]
    dz=np.asarray((0.,0.,1.))
    w,f,uv=shoe_shank()
    G=BVHTree.FromPolygons(move(0,w,True).tolist(),f,all_triangles=False)
    # Real blind floor would fail this if modeled as a hollow decorative ring.
    floor=[]
    for x in np.linspace(-1.8,1.8,7):
        for y in np.linspace(-1.8,1.8,7):
            z=ray(B,(x,y,21.),-dz,17.)
            assert z is not None
            floor.append(float(z[2]))
    assert min(floor)>4.42 and max(floor)<4.49
    assert 12.25<max(v[:,2])-max(floor)<12.50
    phase=np.arange(96)*TAU/96.
    gap=[];wall=[];opened=[];contacts=[]
    for z in (6.6,8.28,9.32,10.99,12.28,13.706,15.45,16.13):
        for a in phase:
            d=np.asarray((np.cos(a),np.sin(a),0.));c=(0.,0.,z)
            i=ray(B,c,d,14.5)
            o=ray(B,c+17.*d,-d,16.7)
            h=ray(G,c+11.*d,-d,10.9)
            assert all(t is not None for t in (i,o,h)),(k,z,a,i,o,h)
            ir=float((i-c)@d);ow=float((o-i)@d)
            g=float((i-h)@d);wall.append(ow)
            if abs(z-9.32)<.07 or abs(z-13.706)<.07:contacts.append(g)
            else:gap.append(g)
            if z==16.13:opened.append(ir)
    assert .87<min(wall)<1.58 and max(wall)<7.0,(min(wall),max(wall))
    assert 4.73<min(opened)<4.88 and 5.21<max(opened)<5.46,(min(opened),max(opened))
    assert min(gap)>.077 and -.231<min(contacts)<-.040 and sum(c<0. for c in contacts)>=11,(k,min(gap),min(contacts))
    assert max(contacts)>.19
    for x in (-6.4,-4.,0.,4.,6.4):
        for y in (-6.,-3.,0.,3.,6.):
            A=ray(B,(x,y,.8),dz,3.)
            C=ray(T,(x,y,5.9),-dz,4.)
            assert A is not None and C is not None and abs(A[2]-C[2])<.024,(k,x,y,A,C)
    # The measured ground-contact area is native geometry, not a certification.
    step=.47
    hits=[];ground=[]
    for x in np.arange(-14.10,14.11,step):
        for y in np.arange(-13.0,13.01,step):
            A=ray(T,(x,y,-.40),dz,3.4)
            if A is not None:
                hits.append(A);ground.append(A[2])
    footprint=len(hits)*step*step
    contact=sum(x<.128 for x in ground)*step*step
    tread=max((x for x in ground if x<.61),default=0.)-min(ground)
    gauge_xy=superxy(AA,4.78,4.42,2.39)
    heel_area=.5*abs(float(np.sum(gauge_xy[:,0]*np.roll(gauge_xy[:,1],-1)-np.roll(gauge_xy[:,0],-1)*gauge_xy[:,1])))
    assert 530.<footprint<655. and 315.<contact<540. and .40<tread<.62,(k,footprint,contact,tread)
    return dict(blind_depth_mm=float(v[:,2].max()-max(floor)),socket_entry_diameter_mm=[2*min(opened),2*max(opened)],
        endstop_floor_mm=[min(floor),max(floor)],fitted_heel_minimum_free_radial_gap_mm=min(gap),
        two_grip_rib_rows_compliant_radial_interference_mm=-min(contacts),gripping_contact_compass_probes=sum(c<0. for c in contacts),
        projected_footprint_area_mm2=footprint,near_plane_tread_area_mm2=contact,heel_tip_reference_area_mm2=heel_area,
        area_ratio_only=footprint/heel_area,minimum_measured_wall_mm=min(wall),true_tread_relief_mm=tread)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==4
    for o in mesh:
        name=o.name.split(".")[0];k=D[name];i=0 if name.startswith("Upright") else 1
        P=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        v=move(i,P,True)
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);V=vol(v,f)
        assert q==0 and V>128. and np.isfinite(v).all(),(name,q,V)
        assert o.data.uv_layers and len(o.data.materials)==(2 if k=="body" else 1)
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"volume_mm3":V,"span_mm":np.ptp(P,axis=0).tolist()}
    v=np.vstack((Q["Turned_Blind_heel_socket_and_load_flange"][0],
                 Q["Turned_Herringbone_mortised_footing"][0]))
    P=move(1,v);aa=float(P[v[:,2]<5.20,2].min());bb=float(P[v[:,2]>13.70,2].min())
    assert abs(aa-bb)<.012 and .032<min(aa,bb)<.068,(aa,bb)
    r["function"]={PREFIX[k]:fit(Q,k) for k in (0,1)}
    r["turned_pose_real_rest_contacts_mm"]=[aa,bb]
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H243 AUDIT PASS",mode,raw,flush=True)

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
    if view=="use":
        # Actual calibrated heel and arch, only as scale/use context for
        # the presentation. Never written to either native asset file.
        h=woven("Studio only / espresso leather narrow heel",(.123,.058,.046),.48,.05,"heel")
        a=woven("Studio only / mocha sole and arch",(.088,.049,.035),.63,.04,"arch")
        parts=parts+[obj("Studio witness only heel stem",shoe_shank(),[h]),obj("Studio witness only leather arch",shoe_sole(),[a])]
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / charcoal cocoa gallery surface")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.027,.020,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.052,-.060,.082),.936,.031,.061,(1.,.934,.866)),
        ("Fine rear rim",(.059,.049,.065),.803,.028,.053,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.041,-.035,.032),.197,.023,.037,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Petal Step / molded heel-support miniature")
    o=bpy.data.objects.new("Petal Step / molded heel-support miniature",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(k,p):
        C=move(k,p)*M;C[2]+=.00023-z
        return C
    if view=="use":
        C=at(0,(1.6,-.9,13.1))
        o.location=Vector(tuple(C+(.074,-.093,.065)));aim(o,C);d.ortho_scale=.105
    elif view=="tread":
        C=at(1,(0.,1.8,1.2))
        o.location=Vector(tuple(C+(.038,.067,.040)));aim(o,C);d.ortho_scale=.064
    elif view=="hero":
        o.location=(.091,-.129,.140);aim(o,(0.,.002,.010));framed(o,parts,size)
    elif view=="back":
        o.location=(-.076,.136,.119);aim(o,(0.,.005,.012));framed(o,parts,size)
    else:
        C=at(0,(0.,.2,12.8))
        o.location=Vector(tuple(C+(-.025,-.048,.062)));aim(o,C);d.ortho_scale=.064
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
    print("H243 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","tread","use"),nargs="?")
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
