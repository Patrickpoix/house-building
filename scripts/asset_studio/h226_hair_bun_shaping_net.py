"""H226 Noma / sewn bun-shaping open hair net, warm chestnut.
Official category references (no logos, geometry or images borrowed):
https://www.capezio.com/products/hair-net-bun-cover
https://www.bloch.com.au/products/30112b-bloch-bun-net-5-pack-dark-brown
Expanded bench pose; loose textile simulation and model-specific fit are not claimed.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
ASSET="H226";STEM="h226-noma-open-bun-net";M=.001
NF=28
STEP=math.tau/NF
EARR=31.8
H=33.8

def vol(v,f):
    z=0.
    for n in sorted(set(map(len,f))):
        a=np.array([p for p in f if len(p)==n])
        for j in range(1,n-1):
            z+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(z/6.)

def geo(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def merge(parts):
    x=[];y=[]
    for v,f in parts:
        n=len(x);x.extend(v);y.extend(tuple(n+i for i in p) for p in f)
    return geo(x,y)

def phi(t):return 1.16*np.asarray(t)+.106*np.sin(math.pi*np.asarray(t))

def skin(t,a):
    T,A=np.broadcast_arrays(t,a)
    s=np.sin(math.pi*T/2)
    R=EARR*np.cos(math.pi*T/2)+4.28*np.sin(math.pi*T)+1.53*T**11
    wf=(1.+.015*np.cos(2.*A-.23)+.006*np.sin(3.*A+.40))
    r=R*wf+.57*np.sin(math.pi*T)*np.sin(5.*A+.41*T)*T
    x=r*np.cos(A)+.99*T**2
    y=.967*r*np.sin(A)-.52*T**2
    z=2.03+H*np.maximum(0.,s)**1.012+.38*np.sin(math.pi*T)**2*np.cos(A*2.+.9)
    return stack(x,y,z)

def normal(t,a):
    delta=1.e-5
    lo=np.clip(np.asarray(t)-delta,0.,1.);hi=np.clip(np.asarray(t)+delta,0.,1.)
    u=skin(hi,a)-skin(lo,a);v=skin(t,np.asarray(a)+delta)-skin(t,np.asarray(a)-delta)
    w=np.cross(v,u)
    return w/np.linalg.norm(w,axis=-1,keepdims=True)

def tube(p,r,closing=False,n=8,vertical=1.):
    p=np.asarray(p,float);L=len(p)
    if closing:a=np.roll(p,1,axis=0);b=np.roll(p,-1,axis=0)
    else:a=np.vstack((p[0],p[:-1]));b=np.vstack((p[1:],p[-1]))
    d=b-a;d/=np.linalg.norm(d,axis=1,keepdims=True)
    h=np.tile((0.,0.,1.),(L,1))
    h[abs(d[:,2])>.89]=(0.,1.,0.)
    w=np.cross(d,h);w/=np.linalg.norm(w,axis=1,keepdims=True)
    z=np.cross(w,d)
    t=np.arange(n)*math.tau/n
    q=p[:,None,:]+np.asarray(r).reshape(-1,1,1)*(w[:,None,:]*np.cos(t)[None,:,None]+
                                  vertical*z[:,None,:]*np.sin(t)[None,:,None])
    f=[]
    for i in range(L if closing else L-1):
        k=(i+1)%L
        for j in range(n):
            l=(j+1)%n
            f.append((i*n+j,i*n+l,k*n+l,k*n+j))
    if not closing:f.extend((tuple(range(n-1,-1,-1)),tuple(range((L-1)*n,L*n))))
    return geo(q.reshape(-1,3),f)

def thread(s,i):
    t=np.linspace(0.,1.,177)
    a=STEP*(i+(.5 if s<0 else 0.))+s*phi(t)
    base=skin(t,a)
    weave=s*.295*np.sin(math.pi*2.*phi(t)/STEP)*np.minimum(1.,t/.10)*np.minimum(1.,(1.-t)/.11)
    w=normal(t,a)
    r=(.268+.010*math.cos(i*1.3))*(1+.058*np.cos(21.*t+i*1.23))
    div=base+weave[:,None]*w
    return tube(div,r,False,9)

def elastic():
    t=np.linspace(0,math.tau,256,endpoint=False)
    c=skin(0.,t)
    c[:,2]=1.80+.125*np.cos(2*t+.4)+.058*np.sin(5*t)
    return tube(c,np.ones(len(c))*1.145,True,14,1.28)

def loop_seams():
    p=[]
    a=np.linspace(0,math.tau,748,endpoint=False)
    c=skin(0.,a);c[:,2]=1.80+.125*np.cos(2*a+.4)+.058*np.sin(5*a)
    n=normal(0,a);n[:,2]=0
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    for s in (-1,1):
        b=c+(1.065+.121*np.sin(43*a+s*.55))[:,None]*n
        b[:,2]+=.526*s+.17*np.sin(45*a+s*.45)
        p.append(tube(b,.194,True,6))
    return merge(p)

def center_joins():
    a=np.linspace(0,math.tau,96,endpoint=False)
    p=[]
    for i in range(3):
        r=1.58+.09*np.cos(a*4.+i)
        c=stack(.99+r*np.cos(a),-.52+r*np.sin(a),35.78+.239*i+.08*np.sin(3.*a))
        p.append(tube(c,.366,True,8))
    # A small flexible gathered crown, not a rigid button or ornament.
    c=stack(.99+.99*np.cos(a),-.52+.91*np.sin(a),36.31+.14*np.sin(a*3.))
    p.append(tube(c,.469,True,10))
    return merge(p)

def design():
    return [("01 / True eastern over-under yarn family","warp",merge([thread(1,i) for i in range(NF)])),
            ("02 / True western over-under yarn family","weft",merge([thread(-1,i) for i in range(NF)])),
            ("03 / Elastic open lower cuff","elastic",elastic()),
            ("04 / Two sewn elastic cuffs","trim",loop_seams()),
            ("05 / Small continuous gathered crown ties","crown",center_joins())]

MATS={
 "warp":("01 Cinnamon nylon warp",(.176,.073,.053),.54,.26),
 "weft":("02 Soft chestnut nylon weft",(.225,.104,.070),.55,.27),
 "elastic":("03 Dark cocoa knit elastic",(.114,.045,.032),.82,.15),
 "trim":("04 Cocoa saddle binder",(.235,.119,.076),.74,.22),
 "crown":("05 Dark chestnut crown ties",(.159,.064,.046),.73,.15),
}

def mat(n,c,r,j=0.):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1.);a.use_nodes=True
    b=a.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*c,1.)
    b.inputs["Roughness"].default_value=r
    b.inputs["Sheen Weight"].default_value=j
    b.inputs["Specular IOR Level"].default_value=.36
    return a

def obj(name,d,m,U=None):
    v,f=d;a=bpy.data.meshes.new(name)
    a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    uv=a.uv_layers.new(name="Portable thread UV")
    if U is None:U=stack((np.arctan2(v[:,1],v[:,0])+math.pi)/math.tau,v[:,2]/38.)
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    uv.data.foreach_set("uv",np.ascontiguousarray(U[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(name,a);bpy.context.scene.collection.objects.link(o);return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET
    s["pose"]="Open, expanded hair-bun net on bench; no hair included in the assets."
    m={k:mat(*a) for k,a in MATS.items()}
    for name,k,p in design():obj(name,p,m[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H226 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    p,ix=np.unique(np.round(v,5),axis=0,return_inverse=True)
    e=[]
    for n in sorted(set(map(len,f))):
        a=ix[np.array([q for q in f if len(q)==n])]
        q=np.stack((a,np.roll(a,-1,axis=1)),axis=-1).reshape(-1,2);q.sort(axis=1);e.append(q)
    edges,c=np.unique(np.concatenate(e),axis=0,return_counts=True)
    assert np.all(edges[:,0]!=edges[:,1])
    return int(sum(c!=2)),int(len(p)-len(edges)+len(f))

def woven_t(n):
    lo=0.;hi=1.;goal=(n+.5)*STEP/2.
    for _ in range(40):
        t=(lo+hi)*.5
        if phi(t)<goal:lo=t
        else:hi=t
    return (lo+hi)*.5

def audit(out,mode):
    s=load(out,mode);o=[o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==len(o)==5
    q={}
    for x in o:
        v=np.array([tuple(x.matrix_world@p.co) for p in x.data.vertices])/M
        f=[tuple(p.vertices) for p in x.data.polygons]
        assert np.isfinite(v).all() and len(x.data.uv_layers) and len(x.data.materials)
        e,h=topology(v,f);z=vol(v,f)
        assert e==0 and z>0,(x.name,e,z)
        q[x.name[:2]]=(v,h,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    warp=q["01"];weft=q["02"];band=q["03"];crown=q["05"]
    assert warp[1]==weft[1]==2*NF
    def ray(o,p,d,l=100.):
        pt,_,_,t=o[2].ray_cast(p,d,l)
        return None if pt is None else (tuple(float(c) for c in pt),float(t))
    aperture=[]
    for a in (np.arange(53)+.327)*math.tau/53:
        c,h=math.cos(a),math.sin(a)
        hit=ray(band,(0,0,1.78),(c,h,0))
        assert hit is not None
        aperture.append(hit[1]*2.)
        for v in (warp,weft,band):
            assert ray(v,(27.7*c,27.25*h,-1.0),(0,0,1),4.45) is None,(a,"open base")
    assert 57.<min(aperture)<59.9 and 61.9<max(aperture)<64.1,aperture
    crossing=[]
    for k in (2,3,4,5,6,7):
        t=woven_t(k)
        for i in (0,3,8,16,23):
            a=STEP*i+phi(t)
            p=skin(t,a);d=normal(t,a)
            R=ray(warp,p+2.*d,-d,4.);S=ray(weft,p+2.*d,-d,4.)
            assert R and S,(k,i,R,S)
            value=S[1]-R[1]
            assert (.43<abs(value)<.75) and value*((-1)**k)>0,(k,i,value)
            crossing.append(abs(value))
    slots=[]
    for t in (.18,.27,.36,.47,.57,.65,.73):
        a=(np.arange(NF)*STEP+phi(t))%math.tau
        b=(np.arange(NF)*STEP+STEP*.5-phi(t))%math.tau
        all_=np.sort(np.r_[a,b]);nxt=np.r_[all_[1:],all_[0]+math.tau]
        for j in np.argsort(nxt-all_)[-9:]:
            ang=.5*(all_[j]+nxt[j]);p=skin(t,ang);d=normal(t,ang)
            holes=[ray(x,p+2.15*d,-d,4.25) for x in (warp,weft)]
            assert all(h is None for h in holes),(t,ang,holes)
            slots.append(float(np.linalg.norm(skin(t,all_[j])-skin(t,nxt[j]))))
    assert min(slots)>2.0,(min(slots),len(slots))
    dims=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 65.5<dims[0]<68.5 and 62.0<dims[1]<66.4 and 35.80<dims[2]<37.65,dims
    assert crown[1]==0
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,closed_component_meshes=len(o),
           expanded_size_mm=dims.tolist(),actual_yarn_paths=2*NF,undercuff_inside_diam_mm=[min(aperture),max(aperture)],
           open_mesh_window_rays=len(slots),smallest_tested_yarn_center_spacing_mm=min(slots),
           genuinely_over_under_crossings=len(crossing),actual_crossing_offset_mm=[min(crossing),max(crossing)],
           note="Closed tubes form an open textile net, not painted holes. No staged hair is included in either format.")
    value=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf-8") as p:p.write(value+"\n")
    print("H226 AUDIT PASS",value,flush=True)

def bun_witness():
    # Stage only: anonymous hair-mass size witness, not an exported human or prop.
    n=168;a=np.linspace(0.,math.tau,n,endpoint=False)
    V=[];U=[]
    for t in np.linspace(0.,1.,57):
        x=skin(t,a);w=.91+.012*np.sin(11*a+9*t)+.010*np.cos(27*a-18*t)
        x[:,:2]*=w[:,None]
        x[:,2]=.35+.914*(x[:,2]-2.03)
        V.append(x);U.append(stack((a/math.tau+.09*t*t)%(1.0),np.zeros(n)+t))
    f=[]
    for j in range(len(V)-1):
        for i in range(n):
            k=(i+1)%n
            f.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
    f.extend((tuple(range(n-1,-1,-1)),tuple(range((len(V)-1)*n,len(V)*n))))
    m=mat("STUDIO ONLY / brushed auburn hair witness",(.372,.181,.071),.68,.07)
    u,v=np.meshgrid(np.arange(512)/512,np.arange(512)/512)
    flow=u+.20*v*v+.042*np.sin(2.*math.pi*v)
    r=.19*np.sin(2.*math.pi*(19*flow-1.12*v))+.12*np.sin(2.*math.pi*(63*flow-.29*v))
    r+=.09*np.sin(2.*math.pi*159*flow)+.058*np.sin(2.*math.pi*219*flow)
    col=np.array((.370,.190,.087))[None,None,:]*(1.+r[:,:,None]+.12*np.cos(math.pi*(v[:,:,None]-.14)))
    col=np.clip(col,0,1)
    c=np.where(col<.0031308,12.92*col,1.055*col**(1./2.4)-.055)
    im=bpy.data.images.new("STUDIO ONLY / directional chestnut strand swirls",512,512,alpha=True)
    im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(np.c_[c.reshape(-1,3),np.ones(u.size)].astype(np.float32).ravel());im.pack()
    n=m.node_tree.nodes;l=m.node_tree.links;t=n.new("ShaderNodeTexImage");t.image=im
    p=n["Principled BSDF"];l.new(t.outputs["Color"],p.inputs["Base Color"])
    return obj("STUDIO ONLY / small wound bun fit witness",geo(np.concatenate(V),f),m,np.concatenate(U))

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    png=out/f"{mode}-{view}-{size}.png"
    if png.exists():raise FileExistsError(png)
    s=load(out,mode)
    if view=="use":bun_witness()
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0,0,-.00009))
    bg=mat("STUDIO ONLY / warm smoke backdrop",(.060,.044,.038) if view!="use" else (.036,.029,.027),.95)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1850.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000082
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,x,p,w,h,col in (
        ("Skimming woven rim and forward strands",(-.117,-.098,.110),14.1,.089,.085,(1.,.941,.861)),
        ("Small warm net back",(.073,.105,.092),9.1,.074,.101,(1.,.876,.798)),
        ("Quiet cooler thread return",(.086,-.097,.094),5.7,.096,.076,(.880,.944,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=p;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=x;aim(o,(0.,0.,.016))
    wr=bpy.data.worlds.new("STUDIO ONLY / quiet soft ambient")
    wr.use_nodes=True;s.world=wr
    b=wr.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.463,.445,.458,1);b.inputs["Strength"].default_value=.13
    d=bpy.data.cameras.new("Woven size record");o=bpy.data.objects.new("Woven size record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.00048;d.clip_end=5
    if view=="hero":
        o.location=(.066,-.114,.092);aim(o,(0.,0.,.016));d.ortho_scale=.094
    elif view=="use":
        o.location=(.062,-.099,.115);aim(o,(0.,0.,.015));d.ortho_scale=.092
    else:
        o.location=(.079,-.119,.061);aim(o,(0.,-.003,.016));d.ortho_scale=.086
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.28
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H226 RENDER COMPLETE",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?")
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
