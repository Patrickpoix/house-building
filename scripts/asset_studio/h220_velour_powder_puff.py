"""H220 Nacre / hand-sewn velour powder puff with an open elastic ribbon.
Use references, not cloned geometry: Laura Mercier and Huda Beauty.
https://www.lauramercier.com/products/velour-puff
https://hudabeauty.com/en-at/products/easy-bake-powder-puff-duo-hb01289
Original unbranded powder accessory, not a sponge, compact or health claim.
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

ASSET="H220"
STEM="h220-nacre-velour-powder-puff"
M=.001
W=27.72
CY=-5.6

def signed(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        a=np.array([q for q in f if len(q)==n])
        for i in range(1,n-1):ans+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,i]],v[a[:,i+1]]))
    return float(ans/6.)

def geo(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if signed(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def xy(theta):
    t=theta-math.pi/2.
    return 33.10*(1+.117*np.cos(3*t)+.046*np.cos(t)-.023*np.cos(2*t)
                  +.008*np.sin(2*t)-.005*np.sin(4*t))

def crest(r,t):
    # Soft cushion curvature, subdued non-repeating edge gathering.
    return 10.65-1.29*r*r-1.43*r**8 + .18*r*r*np.sin(3*t+.34)+.11*r**3*np.sin(7*t+.88)

def foot(r,t):
    return .26+.55*r*r+.80*r**8+.075*r*r*np.cos(t+.4)+.095*r**3*np.sin(4*t)

def piping_height(a):
    return 4.60+.151*np.sin(3*a+.66)+.118*np.sin(7*a-.33)

def shell():
    n=224;ts=np.arange(n)*math.tau/n;P=xy(ts);X=np.cos(ts);Y=np.sin(ts)
    levels=[]
    for r in np.linspace(.025,.973,30):
        levels.append((r,crest(r,ts)))
    z=piping_height(ts)
    for r,h in ((.990,crest(.973,ts)-.34),(1.006,crest(.973,ts)-.79),(1.021,6.58+.24*np.sin(ts*3.)),
                 (1.034,z+.88),(1.037,z),(1.030,z-.86),(1.017,2.92+.19*np.cos(ts*4.)),
                 (1.001,2.21+.16*np.sin(ts*4.)),(.988,foot(.973,ts)+.43)):
        levels.append((r,h))
    for r in np.linspace(.973,.025,30):
        levels.append((r,foot(r,ts)))
    vv=np.concatenate([np.stack((r*P*X,r*P*Y,h),axis=-1) for r,h in levels])
    v=np.concatenate((vv,[[0.,0.,10.65],[0.,0.,.26]]))
    f=[];m=len(levels)
    for i in range(m-1):
        for k in range(n):
            j=(k+1)%n
            f.append((i*n+k,(i+1)*n+k,(i+1)*n+j,i*n+j))
    for k in range(n):
        j=(k+1)%n
        f.extend(((m*n,k,j),(m*n+1,(m-1)*n+j,(m-1)*n+k)))
    return geo(v,f)

def stack(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

def grid_shell(hi,lo):
    ny,nx,_=hi.shape;N=ny*nx
    p=np.concatenate((hi.reshape(N,3),lo.reshape(N,3)));f=[]
    for j in range(ny-1):
        for i in range(nx-1):
            k=j*nx+i;a=(k,k+1,k+nx+1,k+nx)
            f.extend((a,tuple(N+t for t in a[::-1])))
    E=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(N-2,N-nx-1,-1))+[j*nx for j in range(ny-2,0,-1)]
    for a,b in zip(E,E[1:]+E[:1]):f.append((b,a,a+N,b+N))
    return geo(p,f)

def strap_height(x,y,u,v):
    t=np.arctan2(y,x);r=np.hypot(x,y)/xy(t)
    support=crest(r,t)
    arc=13.52*np.maximum(0.,1.-np.abs(u)**2.47)**1.59
    lo=support+arc-.375+.25*v*v*(1.-np.abs(u)**7)
    hi=lo+.790-.177*np.abs(v)**12-.055*np.abs(u)**14
    return hi,lo

def ribbon():
    u,v=np.meshgrid(np.linspace(-1.,1.,129),np.linspace(-1.,1.,41))
    x=W*u*(1.-.018*np.abs(v)**10*np.abs(u)**8)
    y=CY+10.12*v*(1.-.068*u*u)
    a,b=strap_height(x,y,u,v)
    return grid_shell(stack(x,y,a),stack(x,y,b))

def cord(points,r=.27,closing=False,n=8):
    p=np.asarray(points,float);L=len(p)
    v=[];f=[]
    for i,q in enumerate(p):
        a=p[(i-1)%L] if closing else p[max(i-1,0)]
        b=p[(i+1)%L] if closing else p[min(L-1,i+1)]
        u=b-a;u=u/np.linalg.norm(u)
        k=np.array([0.,0.,1.]) if abs(u[2])<.86 else np.array([0.,1.,0.])
        w=np.cross(u,k);w/=np.linalg.norm(w)
        l=np.cross(w,u)
        for t in np.arange(n)*math.tau/n:v.append(q+r*(np.cos(t)*w+np.sin(t)*l))
    for i in range(L if closing else L-1):
        k=(i+1)%L
        for j in range(n):
            b=(j+1)%n
            f.append((i*n+j,i*n+b,k*n+b,k*n+j))
    if not closing:f.extend((tuple(range(n-1,-1,-1)),tuple(range((L-1)*n,L*n))))
    return geo(v,f)

def merge(P):
    q=[];f=[]
    for v,a in P:
        n=len(q);q.extend(v)
        f.extend(tuple(i+n for i in t) for t in a)
    return geo(q,f)

def seam():
    a=np.arange(232)*math.tau/232;R=xy(a)*1.034
    return cord(stack(R*np.cos(a),R*np.sin(a),piping_height(a)+.16),.52,True,10)

def pickstitches():
    out=[]
    for a in np.arange(57)*math.tau/57:
        t=a+np.linspace(-.012,.012,6);R=xy(t)*1.046
        out.append(cord(stack(R*np.cos(t),R*np.sin(t),piping_height(t)+.23+.04*np.sin(t*11.)),.107,False,6))
    return merge(out)

def anchors():
    out=[]
    for s in (-1,1):
        for xx in (25.55,26.53):
            u=np.full(4,s*xx/W)
            for y in np.linspace(-7.2,7.2,8):
                v=np.linspace(y-.55,y+.55,4)/10.12
                x=W*u*(1.-.018*np.abs(v)**10*np.abs(u)**8)
                Y=CY+10.12*v*(1.-.068*u*u);z,_=strap_height(x,Y,u,v)
                out.append(cord(stack(x,Y,z+.025),.112,False,7))
    return merge(out)

def design():
    return [("01 / Rounded triangular full velour cushion","pile",shell()),
            ("02 / Raised woven elastic finger ribbon","ribbon",ribbon()),
            ("03 / Continuous sewn edge piping","edge",seam()),
            ("04 / Fine rim pick stitching","thread",pickstitches()),
            ("05 / Ribbon anchor bar-tacks","anchor",anchors())]

MATS={
"pile":("01 Oat-rose velour pile",(.423,.275,.207),.87,.31,"pile"),
"ribbon":("02 Woven cocoa-rose elastic",(.201,.074,.064),.71,.20,"ribbon"),
"edge":("03 Deep rose piping",(.230,.098,.086),.78,.23,"edge"),
"thread":("04 Flax rim stitch",(.522,.319,.223),.80,0.,"smooth"),
"anchor":("05 Sand elastic saddle thread",(.462,.260,.204),.80,0.,"smooth"),
}

def make_mat(name,bg,r,sheen,kind):
    m=bpy.data.materials.new(name);m.diffuse_color=(*bg,1.);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*bg,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=sheen
    p.inputs["Specular IOR Level"].default_value=.31
    if kind=="smooth":return m
    # Original portable albedo. Fine directional weave blocks and a separate
    # native micro-height are used at close range; no external textures.
    u,v=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(220+(1 if kind=="ribbon" else 0))
    fuzz=.16*rng.standard_normal(u.shape)
    small=.095*np.sin(math.tau*(32*u-19*v))*np.sin(math.tau*((21*u+29*v)))
    phase=.27*np.sin(math.tau*(9*u-8*v))+.19*np.cos(math.tau*4*v)
    if kind=="ribbon":
        texture=.130*np.sin(math.tau*(78*v)+phase)*np.sin(math.tau*(112*u)-phase)+small
    else:
        texture=.065*np.sin(math.tau*(95*u-126*v)+phase)+small
    # Add one channel axis so a scalar texel field modulates all three RGB channels.
    modulation=(1.+fuzz+texture)[:,:,None]
    rgb=np.clip(np.asarray(bg)[None,None,:]*modulation,0.,1.)
    assert rgb.shape==(768,768,3) and np.isfinite(rgb).all()
    rgb=np.where(rgb<.0031308,12.92*rgb,1.055*rgb**(1./2.4)-.055)
    im=bpy.data.images.new(name+" / original albedo",768,768,alpha=True)
    im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(np.c_[rgb.reshape(-1,3),np.ones(u.size)].astype(np.float32).ravel());im.pack()
    t=n.new("ShaderNodeTexImage");t.image=im;l.new(t.outputs["Color"],p.inputs["Base Color"])
    z=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    z.inputs["Scale"].default_value=4280. if kind=="pile" else 3350.
    z.inputs["Detail"].default_value=2.7
    b.inputs["Strength"].default_value=.29 if kind=="pile" else .19
    b.inputs["Distance"].default_value=.000097
    l.new(c.outputs["Object"],z.inputs["Vector"]);l.new(z.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,p,mat):
    v,f=p;d=bpy.data.meshes.new(n);d.from_pydata((v*M).tolist(),[],f);d.update()
    d.materials.append(mat);uv=d.uv_layers.new(name="Portable fabric UV")
    if n.startswith("02"):
        a=(v[:,0]+W)/(2*W);b=(v[:,1]-CY+10.2)/20.4
    else:
        a=(v[:,0]+36.)/72.;b=(v[:,1]+32.)/73.
    for face in d.polygons:
        face.use_smooth=True
        for i in face.loop_indices:
            q=d.loops[i].vertex_index
            uv.data[i].uv=(float(a[q]),float(b[q]))
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET;s["type"]="Soft velour powder puff with attached, open finger ribbon"
    mats={k:make_mat(*a) for k,a in MATS.items()}
    for name,kind,p in design():obj(name,p,mats[kind])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H220 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def no_open(v,f):
    q={};ix=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in q:q[k]=len(q)
        ix.append(q[k])
    e=Counter()
    for face in f:
        r=[ix[j] for j in face]
        for i,j in zip(r,r[1:]+r[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(n!=2 for n in e.values())

def audit(out,mode):
    s=load(out,mode);objs=[o for o in s.objects if o.type=="MESH"]
    assert len(objs)==len(s.objects)==5
    q={}
    for o in objs:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and o.data.materials
        e=no_open(v,f);vo=signed(v,f)
        assert e==0 and vo>0,(o.name,e,vo)
        q[o.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    body=q["01"];ribbon=q["02"];pipe=q["03"]
    def cast(a,p,d):
        hit,*_=a[1].ray_cast(p,d,120.)
        return None if hit is None else tuple(float(t) for t in hit)
    diam=np.ptp(np.concatenate([p[0] for p in q.values()]),axis=0)
    assert 65<diam[0]<77 and 64<diam[1]<73 and 23.3<diam[2]<25.5,diam
    thickness=[]
    for x,y in ((0,0),(-13,0),(13,0),(0,-13),(0,20),(0,29)):
        p=cast(body,(x,y,32),(0,0,-1));h=cast(body,(x,y,-3),(0,0,1))
        assert p and h
        thickness.append(p[2]-h[2])
    assert 10.25<thickness[0]<10.5 and min(thickness)>7.4,thickness
    clear=[]
    for side in (-1,1):
        for a in np.arange(36)*math.tau/36:
            x=side*7.45+6.45*math.cos(a);z=16.49+5.39*math.sin(a)
            for eye in (body,ribbon):
                assert cast(eye,(x,-39.,z),(0,1,0)) is None,(x,z)
            for y in (-13.7,-9.4,-5.6,-1.4,2.4):
                b=cast(body,(x,y,z),(0,0,-1));r=cast(ribbon,(x,y,z),(0,0,1))
                assert b and r,(x,y,z,b,r)
                clear.append(min(z-b[2],r[2]-z))
    assert min(clear)>.36,min(clear)
    joints=[]
    for x in (-27.42,27.42):
        for y in (-11.3,-5.6,.7):
            b=cast(body,(x,y,32),(0,0,-1))
            r1=cast(ribbon,(x,y,-1),(0,0,1));r2=cast(ribbon,(x,y,32),(0,0,-1))
            assert b and r1 and r2
            joints.append(b[2]-r1[2])
            assert .23<joints[-1]<.41 and r2[2]-b[2]>.22,(x,y,b,r1,r2)
    seam_protr=[]
    for a in np.arange(51)*math.tau/51:
        x,y=math.cos(a),math.sin(a)
        p=(44*x,44*y,float(piping_height(a))+.16);v=(-x,-y,0)
        u=cast(body,p,v);h=cast(pipe,p,v)
        assert u and h,(a,u,h)
        protr=math.hypot(h[0],h[1])-math.hypot(u[0],u[1])
        seam_protr.append(protr)
    assert min(seam_protr)>.29 and max(seam_protr)<.55,(min(seam_protr),max(seam_protr))
    receipt=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,parts=len(objs),mm=diam.tolist(),
                 tested_body_depths_mm=thickness,ribbon_anchors_compressed_into_body_mm=joints,
                 min_open_ribbon_clearance_mm=min(clear),ribbon_cross_section_poses=72,
                 retained_piping_protrusion_mm=[min(seam_protr),max(seam_protr)],
                 note="Passive geometry witnesses only. Powder, makeup, human hand and stage are not included.")
    data=json.dumps(receipt,indent=2,allow_nan=False);dest=out/f"audit-{mode}.json"
    if not dest.exists():
        with dest.open("x",encoding="utf-8") as f:f.write(data+"\n")
    print("H220 AUDIT PASS",data,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="detail":
        rot=Matrix.Rotation(math.radians(147),4,"Y")@Matrix.Rotation(math.radians(11),4,"X")
        ms=[o for o in s.objects if o.type=="MESH"]
        lowest=min((rot@o.matrix_world@v.co).z for o in ms for v in o.data.vertices)
        for o in ms:o.matrix_world=Matrix.Translation((0.,0.,-lowest+.00011))@rot@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.0,location=(0,0,-.00005))
    bg=make_mat("STUDIO ONLY / storm-brown stone",(.023,.018,.022),.92,0.,"smooth")
    n=bg.node_tree.nodes;l=bg.node_tree.links;c=n.new("ShaderNodeTexCoord")
    t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=2090.
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.12;b.inputs["Distance"].default_value=.000085
    l.new(c.outputs["Object"],t.inputs["Vector"]);l.new(t.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,e,k,w,c in (
        ("Raking soft textile window",(-.119,-.067,.138),12.8,.076,.137,(1.,.931,.867)),
        ("Rose back highlight",(.075,.113,.101),8.5,.097,.060,(1.,.911,.864)),
        ("Subdued cool return",(.057,-.109,.093),4.5,.078,.092,(.871,.925,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=k;d.size_y=w;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,.006,.014))
    w=bpy.data.worlds.new("STUDIO ONLY / tint ambient");w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.44,.434,.469,1)
    b.inputs["Strength"].default_value=.113
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.0004;d.clip_end=3
    if view=="hero":
        o.location=(.078,-.105,.138);aim(o,(0,.005,.011));d.ortho_scale=.101
    else:
        o.location=(-.121,-.078,.147);aim(o,(0,.005,.027));d.ortho_scale=.102
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for a in pref.devices:a.use=a.type=="OPTIX" and "RTX" in a.name
    assert any(a.use for a in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.28
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H220 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?");p.add_argument("view",choices=("hero","detail"),nargs="?")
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
