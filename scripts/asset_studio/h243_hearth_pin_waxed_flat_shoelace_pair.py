"""H243 Hearth Pin: one pair of warm waxed-cotton flat replacement shoe laces.
Construction references only, no proprietary patterns or logos:
https://eu.redwingshoes.com/c/accessories/laces/48-inch
https://mk-marko.pl/en/waxed-shoelaces/
Both laces match; one is spiralled and one gently folded for display. Each
end has a real compressed yarn tail and an open-bore, rolled brass aglet.
The optional eyelet picture places one existing tip through a studio-only ring.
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

ASSET="H243";STEM="h243-hearth-pin-waxed-flat-shoelace-pair";M=.001;TAU=math.tau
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

LEN=1199.0;R_EYE=2.245
NAMES={0:"Coiled",1:"Folded"}
CENTERS=[np.array((-149.5,46.0)),np.array((74.,-30.5))]
ANGLES=[.24,-.16]

def _cubic_run(ctrl,n=246):
    t=np.linspace(0.,1.,n,endpoint=False);u=1.-t
    return u[:,None]**3*ctrl[0]+3.*(u*u*t)[:,None]*ctrl[1]+3.*(u*t*t)[:,None]*ctrl[2]+t[:,None]**3*ctrl[3]

def path0():
    u=np.linspace(0.,1.,3990)
    a=-.49+3.67*TAU*u;r=13.40+43.40*u+12.80*(1.-np.exp(-132.*u))
    return stack(1.112*r*np.cos(a),.927*r*np.sin(a))

DRAPE=np.asarray((
    (-109.,-62.),(-72.,-62.),(46.,-63.),(91.,-62.),
    (136.,-61.),(134.,-34.),(90.,-32.),
    (46.,-30.),(-48.,-31.),(-92.,-29.),
    (-136.,-27.),(-136.,2.),(-93.,4.),
    (-50.,6.),(52.,3.5),(96.,7.),
    (140.,10.5),(138.,42.),(94.,42.),
    (50.,42.),(-46.,38.),(-91.,40.),
    (-136.,42.),(-137.,75.),(-92.,78.),
    (-47.,81.),(36.,80.),(99.,80.)))

def path1():
    xy=[]
    for i in range(0,len(DRAPE)-1,3):xy.extend(_cubic_run(DRAPE[i:i+4]))
    return np.asarray(xy+[DRAPE[-1]])

def plan(k):
    a=path0() if not k else path1()
    aa=unit(a[1]-a[0]);bb=unit(a[-1]-a[-2])
    q=np.vstack((np.linspace(a[0]-aa*(27.0 if k else 23.0),a[0],65,endpoint=False),a,
       np.linspace(a[-1],a[-1]+bb*29.,66)[1:]))
    t=ANGLES[k];R=np.array(((np.cos(t),-np.sin(t)),(np.sin(t),np.cos(t))))
    q=q@R.T
    T=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    u=T/T[-1];s=u*LEN;d=np.minimum(s,LEN-s)
    root=2.73 if not k else 3.93
    z=root+S((d-32.5)/48.)*(.46+.613*np.cos(s/72.)+.914*np.sin(s/121.)**2+
                             .809*np.cos(s/58.+.2)**2)
    q*=LEN/T[-1]
    for i in range(3):
        vv=stack(q[:,0],q[:,1],z)
        path=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(vv,axis=0),axis=1))]
        q*=LEN/path[-1]
    vv=stack(q[:,0]+CENTERS[k][0],q[:,1]+CENTERS[k][1],z)
    dd=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(vv,axis=0),axis=1))]
    return vv,dd
GUIDES=[plan(0),plan(1)]

def frame(k,s):
    v,T=GUIDES[k];s=np.asarray(s);u=np.clip(s,0.,LEN)
    def interpolate(x):return stack(*(np.interp(x,T,v[:,j]) for j in range(3)))
    p=interpolate(u)
    t=unit(interpolate(u+.51)-interpolate(u-.51))
    p=p+t*(s-u)[...,None]
    n=unit(stack(-t[...,1],t[...,0],0.))
    b=unit(np.cross(t,n))
    d=np.minimum(s,LEN-s)
    psi=S((d-23.)/34.)*(.265*np.sin(s/90.+k*.34)+.187*np.sin(s/35.9)+
         .122*np.cos(s/139.)+.708*(np.exp(-((s-390.)/55.)**2) if k else .0))
    U=np.cos(psi)[...,None]*n+np.sin(psi)[...,None]*b
    V=np.cos(psi)[...,None]*b-np.sin(psi)[...,None]*n
    return p,t,U,V

def warp(k,s,x,h):
    s,x,h=np.broadcast_arrays(s,x,h)
    p,D,U,V=frame(k,s)
    return p+U*x[...,None]+V*h[...,None]

def cloth(k):
    s=np.unique(np.r_[np.linspace(0.,LEN,912),[.5,1.4,4.,17.6,18.3,20.,23.,28.,
                                  LEN-28.,LEN-23.,LEN-20.,LEN-18.3,LEN-17.6,LEN-4.,LEN-1.4,LEN-.5]])
    # Do not place duplicate cap rings close enough to weld on glTF reimport.
    s=s[s>=0.]
    a=np.arange(44)*TAU/44.;c=np.cos(a);l=np.sin(a)
    d=np.minimum(s,LEN-s);openout=S((d-17.45)/8.85)
    shape=1.16+.052*S((d-.38)/13.06)+.107*np.exp(-((d-11.86)/.61)**2)+.109*np.exp(-((d-14.58)/.57)**2)
    w=3.453+.056*np.cos(s*.281)+.049*np.sin(s/11.65)
    mix=openout[:,None]
    x=shape[:,None]*c[None,:]*(1.-mix)+mix*w[:,None]*np.sign(c)*abs(c)**.67
    ribs=.041*np.cos(s/1.11)+.035*np.sin(s/4.1)
    h=(shape[:,None]*.882*l[None,:])*(1.-mix)+mix*(.775+ribs[:,None])*np.sign(l)*abs(l)**.524
    v=warp(k,s[:,None],x,h).reshape((-1,3));f=[]
    mi=[]
    for j in range(len(s)-1):
        f+=rows(j*len(a),(j+1)*len(a),len(a))
        mid=.5*(d[j]+d[j+1])
        for i in range(len(a)):
            edge=abs(c[i]+c[(i+1)%len(a)])*.5
            mi.append(2 if mid<=17.52 or edge>.937 else (1 if edge>.742 else 0))
    f.extend((tuple(range(len(a))),tuple(range(len(v)-1,len(v)-len(a)-1,-1))));mi.extend((2,2))
    q=stack(np.broadcast_to(s[:,None],x.shape)/39.,x/6.9+.5).reshape((-1,2))
    return (*data(v,f),q),mi

def turn(k,which,g,N=128,shaped=False):
    a=np.arange(N)*TAU/N;c=np.cos(a);b=np.sin(a)
    v=[];f=[];uv=[]
    for rad,d,xshape in g:
        s=d if which==0 else LEN-d
        if shaped:
            crimp=np.exp(-((d-11.84)/.73)**2)+.88*np.exp(-((d-14.61)/.56)**2)
            flat=(.039+.083*crimp)*xshape*cubic(np.abs(c),[0.,.79,.92,1.],[0.,0.,.52,1.])
            seam=.030*xshape*np.exp(-((np.angle(np.exp(1j*(a-.71))))/.081)**2)
            r=rad-flat-seam
        else:r=rad+0.*a
        Q=warp(k,s,r*c,r*b)
        v.extend(Q);uv.extend(stack(d/18.+a*0.,.5+.47*b))
    for j in range(len(g)):
        f+=rows(j*N,((j+1)%len(g))*N,N)
    v,f=data(v,f)
    return v,f,np.asarray(uv)

AG=[(1.36,-1.11,0.),(1.49,-1.304,.95),(1.60,-1.316,1.),
 (1.73,-1.20,1.),(1.795,-.997,1.),(1.820,-.715,1.),(1.833,-.29,1.),
 (1.847,.35,1.),(1.851,1.42,1.),(1.849,2.85,1.),(1.845,5.6,1.),(1.847,7.8,1.),
 (1.852,10.1,1.),(1.846,11.44,1.),(1.838,11.8,1.),(1.843,12.2,1.),
 (1.845,13.51,1.),(1.836,14.43,1.),(1.839,14.83,1.),(1.853,15.51,1.),
 (1.857,16.65,1.),(1.853,17.19,1.),(1.825,17.58,1.),(1.749,17.77,1.),
 (1.625,17.89,.95),(1.467,17.88,.33),(1.372,17.69,0.),(1.337,17.48,0.),
 (1.335,16.82,0.),(1.328,15.6,0.),(1.307,14.4,0.),(1.316,13.,0.),
 (1.304,11.86,0.),(1.318,11.23,0.),(1.340,8.9,0.),(1.352,4.83,0.),
 (1.365,1.43,0.),(1.383,-.28,0.),(1.369,-.891,0.)]
EYE=[(2.245,3.37,0.),(2.25,4.22,0.),(2.38,4.80,0.),(2.69,5.09,0.),
 (3.15,5.24,0.),(3.93,5.35,0.),(4.31,5.27,0.),(4.49,5.04,0.),
 (4.42,4.77,0.),(3.75,4.56,0.),(3.21,4.53,0.),(2.97,4.28,0.),
 (2.97,3.61,0.),(3.25,3.55,0.),(3.77,3.35,0.),(3.98,3.13,0.),
 (3.92,2.82,0.),(3.46,2.73,0.),(2.90,2.74,0.),(2.51,2.87,0.),(2.29,3.05,0.)]
MATS={
 "lace":("Hearth Pin / honey-oat lightly waxed cotton",(.348,.195,.106),.632,.235,"shell"),
 "stripe":("Hearth Pin / clay red warp selvedge",(.253,.073,.040),.689,.235,"stripe"),
 "ends":("Hearth Pin / fine coffee cotton edge yarn",(.144,.059,.034),.748,.184,"ends"),
 "brass":("Hearth Pin / brushed browned brass aglet",(.432,.267,.141),.343,.00,"brushed"),
}
def design():
    for k in (0,1):
        name=NAMES[k]
        g,mi=cloth(k)
        yield name+"_Flat_waxed_cotton_shoelace","lace",g,mi
        for i in (0,1):
            yield name+("_Aglet_A" if i==0 else "_Aglet_B"),"brass",turn(k,i,AG,shaped=True),None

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
    rng=np.random.default_rng(243+len(k))
    if k=="brushed":
        p.inputs["Metallic"].default_value=.80
        p.inputs["Coat Weight"].default_value=.11
        texture=.028*np.cos(TAU*(17.*U+291.*V))+.020*rng.standard_normal(U.shape)+.047*np.sin(TAU*V*7.)
    else:
        phase=(13.*V)%1.
        weft=.104*np.cos(TAU*(63.*U+phase*.28))*np.cos(TAU*phase)+.075*np.sin(TAU*phase)
        pilling=.022*rng.standard_normal(U.shape)
        texture=weft+.045*np.sin(TAU*(17.*U+4.*V))+.026*np.cos(TAU*(21.*U+31.*V))+pilling
    c=np.asarray(c)
    I=img(n+" / original woven cotton or rolled metal grain",c[None,None,:]*(1.0+texture[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=3920.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.25 if k in ("shell","stripe","ends") else .082
    bump.inputs["Distance"].default_value=.000096
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric cotton wale and aglet machining UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Matched pair of 120 cm flat waxed-cotton shoelaces with four open-bore rolled brass aglets, coil and laid display poses."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["stripe"],mats["ends"]] if k=="lace" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="lace":o["construction"]="Fine flat waxed cotton rolling into compressed cylindrical tips, with a clay warp stripe and coffee edge yarn."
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
    return None if hit is None else np.array(tuple(hit),dtype=float)

def tip_fit(Q,E,k,which):
    ax=[];body=[];bore=[];radial=[];clear=[];tight=[]
    for d in np.r_[np.linspace(.20,16.96,12),11.86,14.58]:
        s=d if which==0 else LEN-d
        C,t,n,u=frame(k,s)
        for a in np.arange(24)*TAU/24.:
            J=n*np.cos(a)+u*np.sin(a)
            q=ray(Q,C,J,3.);p=ray(Q,C+2.8*J,-J,2.)
            b=ray(E,C+2.8*J,-J,2.7)
            assert all(i is not None for i in (q,p,b)),(k,which,d,a,q,p,b)
            r0=float((q-C)@J);r1=float((p-C)@J);r2=float((b-C)@J)
            assert r1>r0+.24 and r1<R_EYE-.33,("Gauge aperture",r0,r1,r2)
            assert abs((q-C)@t)<.014 and abs((p-C)@t)<.014
            bore.append(r0);radial.append(r1);body.append(r2)
            dt=r0-r2
            if min(abs(d-11.86),abs(d-14.58))<.94:tight.append(dt)
            else:clear.append(dt)
    assert 1.27<min(bore)<max(bore)<1.41 and 1.70<min(radial)<max(radial)<1.91
    assert min(clear)>.071 and -.023<min(tight)<.038,(k,which,min(clear),min(tight),max(tight))
    for q in (-1.,19.):
        s=q if not which else LEN-q;C,t,n,u=frame(k,s);d=t*(1 if not which else -1)
        f=ray(Q,C,d if q<0 else -d,22.)
        assert f is None,("Open aglet axis",k,which,q,f)
    v,_T=GUIDES[k]
    end1=frame(k,-1.31 if not which else LEN+1.31)[0]
    end2=frame(k,17.79 if not which else LEN-17.79)[0]
    for d in np.linspace(-1.31,17.79,21):
        s=d if not which else LEN-d
        c,*_=frame(k,s)
        ax.append(float(np.linalg.norm(np.cross(c-end1,unit(end2-end1)))))
    assert max(ax)<.015,("Rigid tipped axis was not straight",k,which,max(ax))
    return dict(aglet_bore_diameter_mm=[2*min(bore),2*max(bore)],real_outer_diameter_mm=[2*min(radial),2*max(radial)],
         representative_4_49mm_eyelet_radial_clearance_mm=R_EYE-max(radial),
         two_crimp_minimum_fit_mm=min(tight),uncrimped_min_gap_mm=min(clear),straight_run_max_drift_mm=max(ax))

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==6
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(i.vertices) for i in o.data.polygons]
        q=topology(v,f);V=vol(v,f)
        assert q==0 and V>5. and np.isfinite(v).all(),(name,q,V)
        assert o.data.uv_layers and len(o.data.materials)==(3 if k=="lace" else 1)
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    for k in (0,1):
        name=NAMES[k];v,E=Q[name+"_Flat_waxed_cotton_shoelace"]
        t=np.linspace(40.,LEN-40.,143)
        sections=[];weave=[];gauge=[]
        for T in t:
            c,tg,n,h=frame(k,T)
            dest=[]
            for d in (-1.,1.):
                p=ray(E,c+d*n*5.,-d*n,5.1)
                q=ray(E,c+d*h*3.,-d*h,3.1)
                assert p is not None and q is not None,(k,T,p,q)
                dest.append((p,q))
            a,b=dest
            sections.append((a[0]+b[0])*.5)
            weave.append(float(np.linalg.norm(a[0]-b[0])))
            gauge.append(float(np.linalg.norm(a[1]-b[1])))
        raw=GUIDES[k][1][-1]
        sag=float(np.linalg.norm(np.diff(sections,axis=0),axis=1).sum()+80.)
        assert 1198.99<raw<1199.01 and 1195.4<sag<1199.5,(k,raw,sag)
        assert 6.65<min(weave)<max(weave)<7.13 and 1.36<min(gauge)<max(gauge)<1.78,(k,min(weave),max(weave),min(gauge),max(gauge))
        r[name]={"actual_sampled_length_mm":sag,"model_centerline_mm":raw,"lace_width_mm":[min(weave),max(weave)],
          "cloth_thickness_mm":[min(gauge),max(gauge)],
          "aglet":{str(i):tip_fit(Q[name+("_Aglet_A" if i==0 else "_Aglet_B")][1],E,k,i) for i in (0,1)}}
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
    if view=="eyelet":
        # Display jig, never written to the .blend or the .glb.
        m=woven("Studio only / dark rubbed copper eyelet",(.125,.063,.041),.36,.0,"metal")
        parts=parts+[obj("Studio only eyelet witness",turn(1,0,EYE),[m])]
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00056-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / charcoal-walnut cotton canvas")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.028,.020,.022,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.293,-.298,.393),16.7,.175,.294,(1.,.934,.866)),
        ("Fine rear rim",(.277,.227,.296),15.1,.127,.252,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.222,-.182,.138),4.7,.112,.162,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.018,.011))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Hearth Pin / waxed cotton product record")
    o=bpy.data.objects.new("Hearth Pin / waxed cotton product record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    def at(k,t):
        p,u,n,h=frame(k,t)
        C=p*M;C[2]+=.00056-z
        return C,u,n,h
    if view=="eyelet":
        C,t,n,h=at(1,8.8)
        o.location=Vector(tuple(C-t*.043-n*.047+h*.044));aim(o,C);d.ortho_scale=.058
    elif view=="tips":
        C,t,n,h=at(0,9.2)
        o.location=Vector(tuple(C-t*.040+n*.031+h*.029));aim(o,C);d.ortho_scale=.057
    elif view=="hero":
        o.location=(.192,-.267,.682);aim(o,(0.,.010,.005));framed(o,parts,size)
    elif view=="back":
        o.location=(-.106,.259,.620);aim(o,(0.,.012,.005));framed(o,parts,size)
    else:
        C,t,n,h=at(1,25.6)
        o.location=Vector(tuple(C-t*.054-n*.059+h*.102));aim(o,C);d.ortho_scale=.164
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.57
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H243 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","tips","eyelet"),nargs="?")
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
