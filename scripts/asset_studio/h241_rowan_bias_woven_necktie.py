"""H241 Rowan: bias-woven, contrast-tipped traditional necktie, newly drawn.
Construction references only:
https://www.drakes.com/blogs/news/the-drakes-guide-to-ties
https://www.charlestyrwhitt.com/us/silk-grenadine-tie---black/TIL0482BLK.html
18th-c. tobacco rose is interpreted as a modern soft wool-silk herringbone;
in-house proportions, silk tipping and functioning keeper, no marks or wearer.
The display pose is untied and softly bent. No calibration tail is exported.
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

ASSET="H241";STEM="h241-rowan-bias-woven-necktie";M=.001;TAU=math.tau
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

# Centreline measured in actual millimetres, including around the open fold.
# Six C1 Bezier spans with soft asymmetric changes in direction.
GUIDE=np.asarray(((-145.,-371.),(-127.,-312.),(-104.,-221.),(-105.,-154.),
       (-106.,-87.),(-135.,26.),(-121.,125.),(-107.,224.),(-78.,297.),(0.,312.),
       (78.,327.),(145.,249.),(135.,154.),(125.,59.),(63.,-34.),(89.,-116.),
       (115.,-198.),(151.,-242.),(130.,-312.)))
RAW=[]
for s0 in range(0,len(GUIDE)-1,3):
    U=np.arange(384)/384.;V=1.-U;G=GUIDE[s0:s0+4]
    RAW.extend(V[:,None]**3*G[0]+3*(V**2*U)[:,None]*G[1]+3*(V*U**2)[:,None]*G[2]+U[:,None]**3*G[3])
RAW=np.asarray(RAW+[GUIDE[-1]])
ARC=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(RAW,axis=0),axis=1))]
L=float(ARC[-1]);K=244.;BSTEP=1.93
def width(s):
    return cubic(s,[0.,1.6,6.3,19.4,35.,54.,63.,72.,118.,306.,479.,608.,788.,951.,1100.,L-103.,L-49.,L-29.,L-24.,L-15.,L-5.5,L-1.4,L],
       [.36,1.65,5.03,13.97,24.15,38.69,40.65,40.42,38.3,32.71,25.4,19.89,16.86,16.52,17.75,19.58,20.37,20.12,18.29,12.03,4.62,1.64,.35])

def frame(s):
    t=np.asarray(s)
    x=np.interp(t,ARC,RAW[:,0]);y=np.interp(t,ARC,RAW[:,1])
    tg=unit(stack(np.interp(t+.52,ARC,RAW[:,0])-np.interp(t-.52,ARC,RAW[:,0]),
                  np.interp(t+.52,ARC,RAW[:,1])-np.interp(t-.52,ARC,RAW[:,1]),0.))
    n=stack(tg[...,1],-tg[...,0],0.)
    z=6.13+1.81*np.sin((t+29.)/113.)**2+10.88*np.exp(-((t-729.)/203.)**2)+1.04*np.cos(t/58.)
    return stack(x,y,z),tg,n

def warp(s,u,h):
    s,u,h=np.broadcast_arrays(s,u,h)
    c,_,N=frame(s);c=c+N*u[...,None]
    c[...,2]+=h;return c
def weave_uv(s,x,factor=1.):
    return stack((s+x)*.70710678/(187.*factor), (s-x)*.70710678/(187.*factor))
def face_z(s,x,front=True):
    W=width(s)
    u=np.clip(x/W,-1.,1.)
    F=np.maximum(0.,1.-u*u)**.205
    roll=.37*np.exp(-((abs(u)-.928)/.057)**2)
    bulge=.21*np.sin(s/75.+2.3*u)+.12*np.cos(s/36.-2.*u)
    tip=.42+.58*S(np.minimum(s,(L-s))/18.)
    if front:return tip*F*(1.49+roll+.20*np.cos(u*np.pi)+bulge)
    seam=.52*np.exp(-((x-(1.03+.72*np.sin(s/114.)))/1.7)**2)
    flatten=.093*np.cos(2.*np.pi*u)
    return -tip*F*(1.35+roll+bulge*.65+seam+flatten)

def make_envelope():
    s=np.unique(np.r_[np.linspace(0.,L,627),[1.6,6.3,19.4,35.,54.,63.,72.,L-49,L-29,L-24,L-1.4]])
    b=np.arange(64)*TAU/64.;cb=np.cos(b);sb=np.sin(b)
    u=width(s[:,None])*np.sign(cb)[None,:]*abs(cb[None,:])**.86
    z=np.where((sb>=0)[None,:],face_z(s[:,None],u,True),face_z(s[:,None],u,False))
    P=warp(s[:,None],u,z)
    v=P.reshape(-1,3);f=[]
    mi=[]
    mirow=[int(abs(cb[j]+cb[(j+1)%len(b)])*.5>.97) for j in range(len(b))]
    for j in range(len(s)-1):
        f+=rows(j*len(b),(j+1)*len(b),len(b));mi+=mirow
    f.extend((tuple(range(len(b))),tuple(range(len(v)-1,len(v)-len(b)-1,-1))));mi +=[1,1]
    uv=weave_uv(np.broadcast_to(s[:,None],u.shape),u).reshape(-1,2)
    return (*data(v,f),uv),mi

def tipped(which):
    length,x0=(162.,9.1) if which=="wide" else (91.7,7.4)
    p=np.linspace(x0,length,116)
    g=S((p-x0)/6.)*S((length-p)/12.)
    s=p if which=="wide" else L-p
    w=np.maximum(.66,(width(s)-2.47)*.909*g)
    a=np.arange(28)*TAU/28.;ca=np.cos(a);sa=np.sin(a)
    u=w[:,None]*np.sign(ca)*abs(ca)**.66
    # Thin down-facing silk, seated on the rolled envelope and hemmed inside
    # the case edges. The dark twill remains a separately editable piece.
    h=face_z(s[:,None],u,False)-.073+.365*np.sign(sa)[None,:]*abs(sa[None,:])**.58
    P=warp(s[:,None],u,h);v=P.reshape(-1,3);f=[]
    for j in range(len(s)-1):f+=rows(j*len(a),(j+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)-1,len(v)-len(a)-1,-1))))
    uv=weave_uv(np.broadcast_to(s[:,None],u.shape),u,.65).reshape(-1,2)
    return (*data(v,f),uv)

def keep_h(s,u):
    return face_z(s,u,False)-.333-5.97*(1.-S((abs(u)-23.28)/5.51))

def keeper():
    x=np.unique(np.r_[np.linspace(-29.07,29.07,85),-26.49,-23.28,23.28,26.49])
    a=np.arange(28)*TAU/28.;ca=np.cos(a);sa=np.sin(a)
    w=6.59+.22*np.cos(x/8.6)
    t=K+w[:,None]*np.sign(ca)*abs(ca)**.49
    x=np.broadcast_to(x[:,None],t.shape)
    h=keep_h(t,x)+.542*np.sign(sa)*abs(sa)**.64
    P=warp(t,x,h);v=P.reshape(-1,3);f=[]
    for j in range(len(t)-1):f+=rows(j*len(a),(j+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)-1,len(v)-len(a)-1,-1))))
    uv=weave_uv(t,x,.92).reshape(-1,2)
    return (*data(v,f),uv)

def seam_stitches():
    parts=[]
    # Hand-slip-stitched seam with very low arches. The gap in this line under
    # each tipping cover is intentional and the bar tacks secure the panel.
    for s in np.r_[np.arange(161.,L-97.,BSTEP*6.)]:
        t=s+np.linspace(-.69,.69,8)
        u=1.08+.714*np.sin(t/113.)+.23*np.cos((t-s)*2.6)
        lift=.04+.175*np.sin(np.linspace(0.,np.pi,8))
        parts.append(cord(warp(t,u,face_z(t,u,False)-lift),.121,N=8))
    for s,ww in [(154.8,11.4),(L-89.8,8.4)]:
        for t in np.linspace(-ww/2.,ww/2.,17):
            X=t+np.linspace(-.45,.45,8);q=s+np.sin((X-t)*4.)*.255
            lift=.49+.089*np.sin(np.linspace(0.,np.pi,8))
            parts.append(cord(warp(q,X,face_z(q,X,False)-lift),.119,N=8))
    for side in (-1.,1.):
        for s in np.linspace(K-5.3,K+5.3,13):
            u=side*(27.71+np.linspace(-.47,.47,9))
            t=s+.151*np.sin(np.linspace(0.,np.pi,9))
            lift=.46+.14*np.sin(np.linspace(0.,np.pi,9))
            parts.append(cord(warp(t,u,keep_h(t,u)-lift),.149,N=9))
    v,f=concat(parts)
    return v,f,stack(v[:,0]/17.,v[:,1]/17.)

MATS={
  "shell":("Rowan / tobacco-rose herringbone wool-silk",(.250,.092,.065),.53,.27,"herringbone"),
  "roll":("Rowan / hand rolled bias edge",(.192,.066,.054),.58,.26,"roll"),
  "tip":("Rowan / inner mulberry twill tipping",(.076,.029,.042),.57,.16,"tip"),
  "keep":("Rowan / tobacco-rose keeper ribbon",(.175,.048,.044),.59,.19,"keeper"),
  "stitch":("Rowan / chestnut lock and slip thread",(.348,.157,.102),.69,.17,"thread"),
}
def design():
    g,mi=make_envelope()
    yield "Envelope_broad_and_narrow_blades", "shell",g,mi
    yield "Broad_claret_twill_tipping","tip",tipped("wide"),None
    yield "Narrow_claret_twill_tipping","tip",tipped("slim"),None
    yield "Rear_open_slip_keeper","keep",keeper(),None
    yield "Hand_slip_and_bar_tack_thread","stitch",seam_stitches(),None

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
    U,V=np.meshgrid(np.arange(1024)/1024,np.arange(1024)/1024)
    rng=np.random.default_rng(241)
    u=U*72.;v=V*73.
    zig=np.abs(2.*(v%1.)-1.)
    herring=.092*np.cos(TAU*(u*.5+zig*.54))+.038*np.cos(TAU*(1.03*u-1.94*v))
    rib=.065*np.cos(TAU*(u+v)) + .030*np.sin(TAU*(3.*u+.134*np.cos(TAU*v)))
    grain=.017*rng.standard_normal(U.shape)
    p0=(.042*np.sin(TAU*(U+V)*4)+.021*np.cos(TAU*(U-V)*12))
    # Muted spice double repp and a thinner shadow stripe, fired into the
    # bias-woven yarn colour itself. All frequencies wrap at the image border.
    fr=(U+.069)%1.
    br=np.exp(-((fr-.212)/.043)**2)*.475+np.exp(-((fr-.313)/.0124)**2)*.302
    br-=.135*np.exp(-((fr-.378)/.027)**2)+.125*np.exp(-((fr-.754)/.090)**2)
    c=np.asarray(c)
    ff=(herring+rib*.55+p0+grain) if k in ("herringbone","roll","keeper") else (rib+p0*.5+grain)
    hi=np.array((1.,.864,.714))
    I=img(n+" / original seamless portable textile",c[None,None,:]*(1.+ff[:,:,None]+(br[:,:,None]*hi if k in ("herringbone","roll") else 0.)))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=3380.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.235 if k in ("herringbone","roll") else .19
    bump.inputs["Distance"].default_value=.000121
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Rowan on-bias metric cloth UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Untied on-bias wool-silk necktie with a naturally draped centreline, sewn rear keeper and tip lining."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["roll"]] if k=="shell" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="shell":o["construction"]="On-bias main envelope with a wide blade, narrow facing tip, rolled edges and hand sewing."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H241 BUILD COMPLETE",out,flush=True)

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


def ray(tree,p,d,length):
    q,_,_,_=tree.ray_cast(Vector(tuple(p)),Vector(tuple(d)),length)
    return None if q is None else np.asarray(tuple(q),dtype=float)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    design_map={n:k for n,k,_,_ in design()}
    mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(design_map)==5
    Q={}
    for o in mesh:
        name=o.name.split(".")[0];k=design_map[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(i.vertices) for i in o.data.polygons]
        q=topology(v,f);V=vol(v,f)
        assert q==0 and V>.5 and np.isfinite(v).all(),(name,q,V)
        assert len(o.data.materials)==(2 if k=="shell" else 1) and o.data.uv_layers,(name,"UV/material")
        Q[name]=BVHTree.FromPolygons(v.tolist(),f,all_triangles=False)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    E=Q["Envelope_broad_and_narrow_blades"];G=Q["Rear_open_slip_keeper"]
    broad=[];narrow=[];th=[]
    scale=np.linspace(19.,L-18.,65)
    zvec=np.asarray((0.,0.,1.));samples=[]
    for t in scale:
        c,_,n=frame(t);w=width(t)
        points=[ray(E,c+(w+8.)*j*n,-j*n,11.) for j in (-1,1)]
        assert all(p is not None for p in points),(t,points)
        dist=float(np.linalg.norm(points[1]-points[0]))
        assert abs(dist-w*2)<.31,(t,dist,w)
        samples.append((points[0]+points[1])*.5)
    fitted_len=float(np.linalg.norm(np.diff(samples,axis=0),axis=1).sum())
    assert abs(fitted_len+37.-L)<2.5 and 1415.<L<1508.,(L,fitted_len)
    for tag,TT in [(broad,(54.,59.,63.,67.,72.)),(narrow,(L-79.,L-63.,L-49.,L-41.,L-32.))]:
        for t in TT:
            c,_,n=frame(t);w=width(t)
            hits=[ray(E,c+(w+7.)*j*n,-j*n,9.) for j in (-1,1)]
            assert all(p is not None for p in hits)
            tag.append(float(np.linalg.norm(hits[1]-hits[0])))
            for x in (-.49*w,0.,.49*w):
                u=[ray(E,c+n*x+zvec*6.*j,-j*zvec,9.) for j in (-1,1)]
                assert all(y is not None for y in u)
                d=float(u[1][2]-u[0][2])
                assert 2.12<d<4.65,(t,x,d)
                if tag is narrow:th.append(d)
    assert 80.4<max(broad)<82.0 and 39.9<max(narrow)<41.4,(broad,narrow)
    gauge_half_w=max(narrow)*.5+.195;gauge_half_h=max(th)*.5+.13
    clearances=[];crossw=[];probes=0
    for a in np.linspace(K-5.3,K+5.3,9):
        c,_,n=frame(a);m=c+zvec*(-4.70)
        J=[ray(G,m,j*n,32.) for j in (-1,1)]
        assert all(p is not None for p in J),(a,J)
        span=float(np.linalg.norm(J[0]-J[1]))
        assert span>2*gauge_half_w+5.0,(span,gauge_half_w)
        crossw.append(span)
        for x in np.linspace(-gauge_half_w,gauge_half_w,13):
            p=c+n*x
            f=ray(E,p-3.05*zvec,zvec,6.)
            g=ray(G,p-3.05*zvec,-zvec,9.)
            assert f is not None and g is not None,(a,x,f,g)
            delta=float(f[2]-g[2]);clearances.append(delta)
            assert delta>2*gauge_half_h+1.55,(a,x,delta,gauge_half_h)
            probes+=1
    assert min(clearances)>4.75
    # Project the narrow blade tissue envelope through the loop tangent.
    # This models actual tail width/thickness under a flexed flat gauge,
    # rather than treating the keeper as a printed decoration on the back.
    for x in np.linspace(-gauge_half_w,gauge_half_w,17):
        c,t,n=frame(K);start=c+n*x-zvec*4.70-t*15.
        for dz in (-gauge_half_h,0.,gauge_half_h):
            v=start+dz*zvec
            assert ray(E,v,t,30.) is None and ray(G,v,t,30.) is None,(x,dz,"tail ingress")
            probes+=1
    for name,Ss in [("Broad_claret_twill_tipping",(25.,61.,98.,130.)),("Narrow_claret_twill_tipping",tuple(L-p for p in (19.,31.,49.,75.)))]:
        P=Q[name]
        for t in Ss:
            c,_,n=frame(t)
            for x in (-width(t)*.21,width(t)*.21):
                q=ray(P,c+x*n-zvec*8.,zvec,16.)
                v=ray(E,c+x*n-zvec*8.,zvec,16.)
                assert q is not None and v is not None and .18<v[2]-q[2]<.60,(name,t,x,q,v)
    r["function"]={"centerline_mm":L,"physical_sampled_centerline_mm":fitted_len+37.,
      "wide_blade_mm":max(broad),"tail_mm":max(narrow),"tail_thickness_mm":max(th),
      "keeper_min_interior_width_mm":min(crossw),"keeper_shell_gap_mm":[min(clearances),max(clearances)],
      "keeper_passage_ray_probes":probes,"two_tippings_are_thin_seated_separate_cloth":True}
    raw=json.dumps(r,indent=2,allow_nan=False);p=out/f"audit-{mode}.json"
    if not p.exists():p.write_text(raw+"\n",encoding="utf8")
    print("H241 AUDIT PASS",mode,raw,flush=True)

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
    reverse=view in ("back","keeper","tipping")
    if reverse:
        for o in parts:o.rotation_euler.x+=math.pi
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00056-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / charcoal-walnut cotton canvas")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.025,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.412,-.474,.582),38.7,.297,.452,(1.,.934,.866)),
        ("Fine rear rim",(.392,.294,.463),32.0,.271,.332,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.356,-.291,.236),7.6,.180,.265,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.018,.011))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Rowan / bias textile portrait")
    o=bpy.data.objects.new("Rowan / bias textile portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    def at(t,u,h):
        C=warp(t,u,h)*M
        if reverse:C*=np.array((1.,-1.,-1.))
        C[2]+=.00056-z
        return C
    if view=="keeper":
        C=at(K,0.,-4.3);o.location=Vector(tuple(C+(.080,.104,.108)));aim(o,C);d.ortho_scale=.150
    elif view=="tipping":
        C=at(89.,0.,-1.54);o.location=Vector(tuple(C+(-.074,.053,.176)));aim(o,C);d.ortho_scale=.240
    elif view=="hero":
        o.location=(.147,-.299,1.512);aim(o,(0.,.006,.010));framed(o,parts,size)
    elif view=="back":
        o.location=(-.104,.242,1.374);aim(o,(0.,.006,.013));framed(o,parts,size)
    else:
        C=at(104.,-1.9,1.5);o.location=Vector(tuple(C+(-.095,-.113,.180)));aim(o,C);d.ortho_scale=.255
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.54
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H241 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","keeper","tipping"),nargs="?")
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
