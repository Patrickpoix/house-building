"""H218 Meter / 14-piece metric finger ring gauge kit with fitted wooden tray.
Original bench set; mechanics refs: Durston's boxed PrecisionFit and Rio Grande's
half-step flat gauges, not manufacturer geometry or reproductions.
https://durston.com/product/ring-set-d-z-6-half-sizes-1-7kg/
https://www.riogrande.com/product/wedding-ring-style-finger-gauge-set/116024GP/
Digital diameters in millimetres, not an ISO/country sizing claim.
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
ASSET="H218"
STEM="h218-meter-ring-sizing-kit"
M=.001
DIA=tuple(15.+.5*n for n in range(14))
XE=tuple(35.*t-122.5 for t in range(8))
YE=(-49.,0.,49.)
ZBOT=5.39
ZTOP=9.24
N=96
SEG={"0":"abcdef","1":"bc","2":"abdeg","3":"abcdg","4":"bcfg","5":"acdfg",
     "6":"acdefg","7":"abc","8":"abcdefg","9":"abcdfg"}
LINES={"a":((-.79,1.42),(.79,1.42)),"b":((.98,1.22),(.98,.22)),
       "c":((.98,-.22),(.98,-1.22)),"d":((.79,-1.42),(-.79,-1.42)),
       "e":((-.98,-1.22),(-.98,-.22)),"f":((-.98,.22),(-.98,1.22)),
       "g":((-.79,0),(.79,0))}

def volume(v,f):
    return float(sum(np.dot(v[a[0]],np.cross(v[a[j]],v[a[j+1]]))
                     for a in f for j in range(1,len(a)-1))/6.)

def mesh_data(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if volume(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def join(parts,weld=False):
    v=[];f=[];keys={}
    for arr,ff in parts:
        ids=[]
        for p in arr:
            key=tuple(np.round(p,7))
            if not weld or key not in keys:
                keys[key]=len(v);v.append(p)
            ids.append(keys[key])
        f.extend(tuple(ids[i] for i in a) for a in ff)
    return mesh_data(v,f)

def center(i):
    return (XE[i%7]+XE[i%7+1])*.5,(YE[i//7]+YE[i//7+1])*.5

def outer(D,a):
    t=(a-math.pi/2+math.pi)%math.tau-math.pi
    # Smooth integral handle widens just enough for the numeric inlay; it
    # changes only the outside surface, never the effective finger diameter.
    return .5*D+2.32+6.24*np.exp(-(t/.49)**6)

def recess(D,a):
    b=(a+math.pi)%math.tau-math.pi
    return outer(D,a)+1.67+1.02*np.exp(-(b/.30)**4)

def rings(lo):
    nn=len(lo[0]);f=[]
    for k in range(len(lo)):
        q=(k+1)%len(lo)
        for j in range(nn):
            l=(j+1)%nn
            f.append((k*nn+j,k*nn+l,q*nn+l,q*nn+j))
    return mesh_data(np.concatenate(lo),f)

def circles(x,y,z,t,r):
    return np.stack((x+r*np.cos(t),y+r*np.sin(t),np.full_like(t,z)),axis=-1)

def gauge(i):
    x,y=center(i);D=DIA[i];A=np.arange(128)*math.tau/128
    R=outer(D,A);r=.5*D
    p=((ZBOT,R-.42),(ZBOT+.12,R-.17),(ZBOT+.34,R-.035),(ZBOT+.65,R),
       (ZTOP-.53,R),(ZTOP-.27,R-.09),(ZTOP-.07,R-.28),(ZTOP,R-.54),
       (ZTOP,r+.42),(ZTOP-.075,r+.22),(ZTOP-.24,r+.085),(ZTOP-.47,r+.01),
       (ZTOP-.71,r),(ZBOT+.69,r),(ZBOT+.45,r+.012),(ZBOT+.23,r+.092),
       (ZBOT+.06,r+.24),(ZBOT,r+.41))
    return rings([circles(x,y,z,A,r) for z,r in p])

def rr(x,y,r,z,n=72):
    out=[]
    for a,b,k in ((x-r,y-r,0),(-x+r,y-r,90),(-x+r,-y+r,180),(x-r,-y+r,270)):
        for t in np.linspace(k,k+90,n//4)*math.pi/180.:
            out.append((a+r*math.cos(t),b+r*math.sin(t),z))
    return np.array(out)

def prism(arr):
    L=len(arr[0]);v=np.concatenate(arr);f=[tuple(range(L-1,-1,-1))]
    for i in range(len(arr)-1):
        for j in range(L):
            k=(j+1)%L
            f.append((i*L+j,i*L+k,(i+1)*L+k,(i+1)*L+j))
    f.append(tuple(range((len(arr)-1)*L,len(arr)*L)))
    return mesh_data(v,f)

def pad():
    a=np.arange(N)*math.tau/N+math.pi/4.
    u=np.cos(a);v=np.sin(a);d=np.maximum(np.abs(u),np.abs(v))
    parts=[]
    for j in range(14):
        x,y=center(j);dx=17.5*u/d;dy=24.5*v/d
        X=x+dx;Y=y+dy
        def outline(z,s):
            return np.stack((np.where(abs(X)>122.499,X-np.sign(X)*s,X),
                             np.where(abs(Y)>48.999,Y-np.sign(Y)*s,Y),np.full(N,z)),axis=-1)
        c=recess(DIA[j],a)
        ars=[outline(5.25,1.16),circles(x,y,5.25,a,c+.18),circles(x,y,5.45,a,c),
             circles(x,y,8.45,a,c),circles(x,y,8.80,a,c+.17),
             circles(x,y,9.03,a,c+.37),outline(9.03,1.16)]
        f=[]
        for k in range(len(ars)-1):
            for i in range(N):
                l=(i+1)%N
                f.append((k*N+i,k*N+l,(k+1)*N+l,(k+1)*N+i))
        out=np.concatenate(ars)
        parts.append((out,f))
        for i in range(N):
            l=(i+1)%N
            if ((abs(X[i]-122.5)<1.e-6 and abs(X[l]-122.5)<1.e-6) or
                (abs(X[i]+122.5)<1.e-6 and abs(X[l]+122.5)<1.e-6) or
                (abs(Y[i]-49)<1.e-6 and abs(Y[l]-49)<1.e-6) or
                (abs(Y[i]+49)<1.e-6 and abs(Y[l]+49)<1.e-6)):
                r=[outline(z,s)[[i,l]] for z,s in ((5.25,1.16),(5.38,.60),(5.61,.19),(5.86,0),
                                                    (8.44,0),(8.72,.19),(8.92,.61),(9.03,1.16))]
                parts.append((np.concatenate(r),[(2*k+1,2*k,2*k+2,2*k+3) for k in range(len(r)-1)]))
    return join(parts,True)

def bar(a,b,r=.126):
    a=np.asarray(a);b=np.asarray(b);u=(b-a)/np.linalg.norm(b-a)
    v=np.array((-u[1],u[0]))
    p=np.asarray([a-u*.11-v*.48*r,a-u*.11+v*.48*r,a+v*r,b+v*r,
                  b+u*.11+v*.48*r,b+u*.11-v*.48*r,b-v*r,a-v*r])
    h=lambda z:np.c_[p,np.full(len(p),z)]
    return prism([h(ZTOP-.022),h(ZTOP+.013)])

def label(i):
    x,y=center(i);y+=DIA[i]/2.+5.87;t=f"{DIA[i]:.1f}"
    w=sum(2.51 if a!="." else 1.1 for a in t);x0=x-w*.5
    bits=[]
    for s in t:
        if s==".":
            tx=x0+.5
            a=np.linspace(0,math.tau,12,endpoint=False)
            bits.append(prism([circles(tx,y-1.38,z,a,.215) for z in (ZTOP-.023,ZTOP+.016)]))
            x0+=1.1
        else:
            x1=x0+1.255
            for k in SEG[s]:
                e=LINES[k];p=tuple((x1+a[0],y+a[1]) for a in e)
                bits.append(bar(*p))
            x0+=2.51
    return join(bits)

def design():
    p=prism([rr(*a) for a in ((123.45,50.62,5.85,.48),(124.58,51.50,6.14,.62),(125.20,51.86,6.39,1.16),
                            (125.34,52.0,6.58,1.90),(125.34,52.0,6.62,3.83),(124.8,51.59,6.44,4.72),
                            (123.82,50.56,6.12,5.29),(123.30,50.0,5.97,5.34))])
    s=[("01 / Hand-finished warm wood tray","oak",p,True),
       ("02 / Fitted plum microsuede, 14 keyed recesses","plum",pad(),True)]
    for i in range(14):
        s.append((f"03 / Gauge {i+1:02d} / {DIA[i]:.1f} mm","steel",gauge(i),True))
        s.append((f"04 / Gauge {i+1:02d} diameter inlay","ink",label(i),False))
    for y,name in ((-37.2,"front"),(37.2,"back")):
        q=prism([rr(*t) for t in ((99.,2.0,1.33,0.),(99.4,2.3,1.53,.20),(99.4,2.30,1.53,.65),(99.,2.0,1.33,.74))])
        q[0][:,1]+=y
        s.append(("05 / Non-scratch strip "+name,"rubber",q,True))
    return s

MATS={
"steel":("01 Soft satin measuring steel",(.57,.539,.487),.32,.87,.0),
"ink":("02 Flush dark gauge markings",(.032,.023,.019),.61,.05,.0),
"oak":("03 Warm oil-finished walnut",(.165,.072,.034),.46,0.,.43),
"plum":("04 Smoked plum microsuede insert",(.159,.076,.091),.88,0.,.17),
"rubber":("05 Non-marking rubber",(.051,.037,.033),.88,0.,.0),
}

def make_mat(n,c,r,m,grain=0.):
    mat=bpy.data.materials.new(n);mat.diffuse_color=(*c,1.)
    mat.use_nodes=True
    nd=mat.node_tree.nodes;ln=mat.node_tree.links;b=nd["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*c,1.)
    b.inputs["Roughness"].default_value=r;b.inputs["Metallic"].default_value=m
    if grain:
        u,v=np.meshgrid(np.arange(768)/768,np.arange(512)/512)
        rng=np.random.default_rng(218)
        if m==0. and grain>.30:
            a=v+.011*np.sin(math.tau*(1.18*u+.7*v))+.0045*np.sin(math.tau*(4.*u+.6*v))
            k=.47*np.sin(math.tau*(19*a+.09*np.sin(math.tau*2.07*u)))+.24*np.sin(math.tau*45*a)
            k+=.22*np.sin(math.tau*(109*a+.07*np.sin(math.tau*6*u)))+.13*rng.normal(size=v.shape)
        else:
            k=.47*rng.normal(size=v.shape)+.18*np.sin(math.tau*(97*v+27*u))*np.cos(math.tau*(109*u-3*v))
        color=np.clip(np.asarray(c)[None,None,:]*(1.+grain*k[:,:,None]),0.,1.)
        color=np.where(color<.0031308,12.92*color,1.055*color**(1./2.4)-.055)
        img=bpy.data.images.new(n+" / portable albedo",768,512,alpha=True)
        img.colorspace_settings.name="sRGB"
        img.pixels.foreach_set(np.c_[color.reshape(-1,3),np.ones(u.size)].astype(np.float32).ravel());img.pack()
        tex=nd.new("ShaderNodeTexImage");tex.image=img
        ln.new(tex.outputs["Color"],b.inputs["Base Color"])
    return mat

def object_(n,vf,mat,smooth):
    v,f=vf
    m=bpy.data.meshes.new(n);m.from_pydata((v*M).tolist(),[],f);m.update();m.materials.append(mat)
    lu=m.uv_layers.new(name="Portable UV")
    us=(v[:,0]+126.)/252.;vs=(v[:,1]+53.)/106.
    for a in m.polygons:
        a.use_smooth=smooth
        for i in a.loop_indices:
            ix=m.loops[i].vertex_index
            lu.data[i].uv=(float(us[ix]),float(vs[ix]))
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o);return o

def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=wipe()
    s["asset_id"]=ASSET;s["what"]="14 half-millimetre metric internal-diameter finger test pieces, one product with fitted tray."
    s["nominal_internal_diameters_mm"]=list(DIA)
    mats={k:make_mat(*a) for k,a in MATS.items()}
    for name,k,p,sm in design():object_(name,p,mats[k],sm)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H218 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        wipe();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def el(v,f):
    e=Counter();ids={};w=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in ids:ids[k]=len(ids)
        w.append(ids[k])
    for face in f:
        q=[w[i] for i in face]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(c!=2 for c in e.values())

def audit(out,mode):
    s=load(out,mode);ms=[o for o in s.objects if o.type=="MESH"]
    assert len(ms)==32 and len(s.objects)==32
    q={}
    for o in ms:
        v=np.array([tuple(o.matrix_world@x.co) for x in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.uv_layers)>0 and len(o.data.materials)>0
        k=el(v,f);vo=volume(v,f);assert k==0 and vo>1.e-6,(o.name,k,vo)
        q[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(p):
        k=[v for n,v in q.items() if n.startswith(p)]
        assert len(k)==1,(p,len(k))
        return k[0]
    def ray(s,p,d):
        hit,_,_,dd=s[1].ray_cast(p,d,500.)
        return None if hit is None else (tuple(float(x) for x in hit),float(dd))
    tray=get("01 /");pad_obj=get("02 /")
    stats=[]
    for i,D in enumerate(DIA):
        a=get(f"03 / Gauge {i+1:02d}")
        l=get(f"04 / Gauge {i+1:02d}")
        x,y=center(i)
        samples=[];seat=[];mark_gaps=[]
        for t in np.arange(83)*math.tau/83:
            c,d=math.cos(t),math.sin(t)
            for z in (6.15,7.25,8.45):
                L=ray(a,(x,y,z),(c,d,0.))
                R=ray(a,(x,y,z),(-c,-d,0.))
                assert L is not None and R is not None,(i,t,z)
                samples.append(L[1]+R[1])
                assert abs(L[1]+R[1]-D)<.014,(i,D,t,z,L,R)
            z=7.4;rad=float(outer(D,t))+.71
            pocket=ray(pad_obj,(x+rad*c,y+rad*d,z),(c,d,0.))
            rim=ray(a,(x+rad*c,y+rad*d,z),(-c,-d,0.))
            assert pocket is not None and rim is not None
            seat.append(pocket[1]+rim[1])
        assert min(seat)>1.51 and max(seat)<2.84,(i,min(seat),max(seat))
        for p in l[0][::12]:
            cap=ray(a,(float(p[0]),float(p[1]),16.),(0,0,-1.))
            assert cap is not None and 9.15<cap[0][2]<9.26,(i,p,cap)
            mark_gaps.append(abs(cap[0][2]-9.24))
        hole=ray(pad_obj,(x,y,19.),(0,0,-1.))
        floor=ray(tray,(x,y,16.),(0,0,-1.))
        assert hole is None and floor is not None and 5.30<floor[0][2]<5.37
        assert .03<float(a[0][:,2].min())-floor[0][2]<.08
        stats.append(dict(printed_internal_diameter_mm=D,min_measured_mm=min(samples),
                          max_measured_mm=max(samples),lowest_slot_wall_gap_mm=min(seat),
                          highest_slot_wall_gap_mm=max(seat),largest_inlay_support_delta_mm=max(mark_gaps)))
    dims=np.ptp(np.concatenate([x[0] for x in q.values()]),axis=0)
    assert all(abs(float(t)-d)<.05 for t,d in zip(dims,(250.68,104.,9.256))),dims
    r=dict(task=ASSET,mode=mode,app=bpy.app.version_string,parts=len(ms),local_size_mm=dims.tolist(),
           probes_per_diameter=3*83,rim_fit_probes_per_recess=83,individual_gauges=stats,
           notes="One coordinated finger-measuring set. Digital diameters in mm only; no national size mapping or manufacturing certification.")
    value=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf-8") as h:h.write(value+"\n")
    print("H218 AUDIT PASS",value,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="detail":
        # Lift the broadest gauge out of its fitted pocket and set it beside the tray.
        names=("03 / Gauge 14","04 / Gauge 14")
        for pattern in names:
            objs=[o for o in s.objects if o.name.startswith(pattern)]
            assert len(objs)==1
            objs[0].location+=Vector((-.012,-.103,-.00525))
    bpy.ops.mesh.primitive_plane_add(size=2.5,location=(0,0,-.00008))
    charcoal=make_mat("STUDIO ONLY / black cocoa textile",(.019,.012,.015),.94,0.)
    nt=charcoal.node_tree;n=nt.nodes;l=nt.links
    x=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1590.;b.inputs["Distance"].default_value=.00009;b.inputs["Strength"].default_value=.14
    l.new(x.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(charcoal)
    for name,pos,p,a,bb,c in (
        ("Large raking softbox",(-.220,-.310,.330),32,.134,.320,(1.,.921,.841)),
        ("Long pale metallic reflection",(.021,.283,.232),19,.237,.105,(.946,.954,1.)),
        ("Quiet bounce",(.231,-.115,.256),9,.102,.180,(1.,.954,.917)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=p;d.size=a;d.size_y=bb;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,0,.009))
    w=bpy.data.worlds.new("STUDIO ONLY / low warm fill")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.49,.45,.46,1);b.inputs["Strength"].default_value=.14
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.0008;d.clip_end=6
    if view=="hero":
        o.location=(.100,-.191,.395);aim(o,(0,0,.005));d.ortho_scale=.302
    else:
        o.location=(.196,-.206,.228);aim(o,(.074,-.029,.008));d.ortho_scale=.170
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.28
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H218 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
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
