"""H225 Alba / an original long tapered powder makeup brush.
Official function/shape references; no copying of imagery, name or model:
https://www.westman-atelier.com/products/powder-brush
https://hakuhodousa.com/products/i103-powder-blush-contour-brush-tapered-4143
Portably modeled independent tapered fibre bundles, warm walnut wood handle,
rolled champagne ferrule, and a real well holding the filled brush knot.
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
ASSET="H225";STEM="h225-alba-tapered-powder-brush";M=.001
NF=2920;NR=14;NS=5
RZ=143.35

def vol(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        a=np.array([p for p in f if len(p)==n])
        for j in range(1,n-1):ans+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(ans/6.)

def mesh(v,f):
    a=np.asarray(v,dtype=float);b=list(map(tuple,f))
    if vol(a,b)<0:b=[p[::-1] for p in b]
    return a,b

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def lathe(rows,cycle=False,n=112):
    u=np.arange(n)*math.tau/n
    v=np.concatenate([stack(x*np.cos(u),y*np.sin(u),np.full(n,z)) for z,x,y in rows])
    f=[]
    for i in range(len(rows) if cycle else len(rows)-1):
        j=(i+1)%len(rows)
        for l in range(n):
            k=(l+1)%n
            f.append((i*n+l,i*n+k,j*n+k,j*n+l))
    if not cycle:f.extend((tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))))
    return mesh(v,f)

def wood():
    return lathe(((.08,.56,.56),(.08,2.48,2.43),(.15,3.10,3.03),(.38,3.68,3.61),(.84,4.16,4.07),
                  (1.50,4.44,4.37),(3.10,4.60,4.47),(9.30,4.89,4.75),
                  (16.8,5.26,5.10),(28.1,5.82,5.64),(41.3,6.52,6.31),
                  (54.2,7.10,6.85),(64.4,7.62,7.36),(75.2,8.00,7.76),
                  (86.1,8.27,8.00),(97.17,8.43,8.09),(107.54,8.51,8.13),
                  (114.65,8.48,8.11),(116.78,8.43,8.09),(118.0,8.36,8.06),
                  (118.28,8.20,7.96),(118.38,7.70,7.49),(121.70,7.68,7.45),
                  (124.72,7.62,7.39),(126.90,7.58,7.35),(127.03,6.89,6.80),
                  (127.11,.61,.61)))

def ferrule():
    return lathe(((117.46,8.04,7.76),(117.47,8.48,8.11),(117.58,8.67,8.34),(117.93,8.82,8.49),
                  (118.29,8.86,8.53),(119.60,8.85,8.54),(123.92,8.99,8.68),(127.32,9.30,8.98),
                  (131.23,9.72,9.31),(136.13,10.53,9.78),(140.08,11.28,10.38),(143.08,11.82,10.94),
                  (144.82,12.09,11.23),(145.31,12.17,11.31),(145.68,12.09,11.23),
                  (145.91,11.90,11.01),(146.02,11.08,10.23),(145.86,10.82,9.95),
                  (145.52,10.71,9.87),(143.20,10.44,9.63),(138.67,9.76,9.18),
                  (134.48,9.16,8.75),(129.60,8.42,8.02),(124.81,8.00,7.69),
                  (120.20,7.93,7.68),(118.68,7.94,7.70),(117.78,7.98,7.73)),True)

def reveal():
    return lathe(((117.65,8.57,8.26),(117.66,8.75,8.44),(117.72,8.89,8.58),
                  (117.87,8.97,8.66),(118.15,8.97,8.66),(118.32,8.90,8.58),
                  (118.41,8.73,8.41),(118.42,8.61,8.27)),True)

def knot():
    # Molded dark knot at the root. Its exposed height beyond the metal lip
    # is under 1.5 mm; the visible head is independent strands, not a blob.
    return lathe(((140.31,.62,.62),(140.31,8.61,8.13),(140.64,9.59,8.93),
                  (141.93,10.13,9.26),(143.20,10.35,9.50),(145.14,10.50,9.65),
                  (146.30,10.58,9.76),(146.99,10.36,9.58),(147.19,9.90,9.19),
                  (147.23,8.43,8.11),(147.29,4.82,4.78),(147.31,.55,.55)),False)

def fibers():
    rng=np.random.default_rng(225)
    idx=np.arange(NF);aa=idx*(math.pi*(3.-math.sqrt(5.)))+rng.normal(0.,.016,NF)
    q=np.sqrt((idx+.53)/(NF+.21))*.966
    rotU=rng.uniform(-1.,1.,NF)
    x0=10.00*q*np.cos(aa);y0=9.19*q*np.sin(aa)
    initial=RZ+rng.uniform(-.34,.34,NF)
    target=(183.25-12.87*q**1.68+1.11*np.cos(aa*2.17-.46)*q
            +rng.normal(0.,.78,NF)+.204*np.sin(aa*7)*q**2)
    az_tip=aa+.091*q*np.sin(aa*3.3)+rng.normal(0.,.037,NF)
    # Tapered dome broad enough for powder, with slight oval lay and varying ribbons.
    radial=q*(.994+.041*rotU)
    xx1=18.30*radial*np.cos(az_tip)+.91
    yy1=16.92*radial*np.sin(az_tip)-.19
    u=np.linspace(0.,1.,NR)
    u[1:]=np.linspace(.05,1.,NR-1)**1.22
    zz=initial[:,None]+(target-initial)[:,None]*u
    above=np.clip((zz-146.28)/(target[:,None]-146.28),0.,1.)
    flare=(1.-np.exp(-2.54*above))/(1.-math.exp(-2.54))
    dx=rng.uniform(-.71,.71,NF)
    dy=rng.uniform(-.65,.65,NF)
    xx=x0[:,None]+(xx1-x0)[:,None]*flare+np.sin(math.pi*above)*dx[:,None]
    yy=y0[:,None]+(yy1-y0)[:,None]*flare+np.sin(math.pi*above)*dy[:,None]
    path=stack(xx,yy,zz);axis=np.gradient(path,axis=1)
    axis/=np.linalg.norm(axis,axis=2,keepdims=True)
    guide=stack(np.cos(aa),np.sin(aa),np.zeros(NF))[:,None,:]
    b=np.cross(axis,guide);b/=np.linalg.norm(b,axis=2,keepdims=True)
    a=np.cross(b,axis)
    rr=rng.uniform(.100,.161,NF)[:,None]*(1.-.44*u**1.20)*np.maximum(.36,1.-.68*u**9.)
    turn=np.arange(NS)*math.tau/NS
    disp=(a[:,:,None,:]*np.cos(turn)[None,None,:,None]+b[:,:,None,:]*np.sin(turn)[None,None,:,None])*rr[:,:,None,None]
    V=(path[:,:,None,:]+disp).reshape(-1,3)
    f=[];lo=list(range(NS-1,-1,-1));hi=list(range((NR-1)*NS,NR*NS))
    for k in range(NF):
        p=k*NR*NS
        for i in range(NR-1):
            for j in range(NS):
                l=(j+1)%NS;x=p+i*NS
                f.append((x+j,x+l,x+NS+l,x+NS+j))
        f.append(tuple(p+t for t in lo));f.append(tuple(p+t for t in hi))
    uv=stack(.022+.956*u[None,:],(.07+.86*(.5+.5*rotU))[None,:].T*np.ones((NF,NR)))
    U=np.repeat(uv[:,:,None,:],NS,axis=2).reshape(-1,2)
    return mesh(V,f),U

def srgb(rgb):
    x=np.clip(np.asarray(rgb,dtype=float),0.,1.)
    return np.where(x<.0031308,12.92*x,1.055*x**(1./2.4)-.055)

def tex_image(label,rgb):
    h,w,_=rgb.shape
    x=bpy.data.images.new(label,w,h,alpha=True)
    x.colorspace_settings.name="sRGB"
    data=np.c_[srgb(rgb).reshape(-1,3),np.ones(w*h)].astype(np.float32)
    assert data.shape==(w*h,4) and np.isfinite(data).all()
    x.pixels.foreach_set(data.ravel());x.pack()
    return x

def material(label,col,r,metal,style):
    m=bpy.data.materials.new(label);m.diffuse_color=(*col,1.);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*col,1.)
    p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=metal
    if style=="hair":
        u,v=np.meshgrid(np.linspace(0,1,256),np.linspace(0,1,80))
        texels=np.zeros((*u.shape,3))
        shades=((.139,.069,.047),(.238,.120,.072),(.407,.250,.154),(.607,.415,.275))
        for i in range(3):texels[:,:,i]=np.interp(u,(0.,.35,.69,1.),[q[i] for q in shades])
        texels*=((.74+.45*v)+.055*np.sin(2*math.pi*(v*21.+u*.28)))[:,:,None]
        t=n.new("ShaderNodeTexImage");t.extension="EXTEND";t.image=tex_image(label+" / rooted fibre ends",texels)
        l.new(t.outputs["Color"],p.inputs["Base Color"])
        p.inputs["Sheen Weight"].default_value=.26;p.inputs["Specular IOR Level"].default_value=.30
        if "Anisotropic IOR Level" in p.inputs:p.inputs["Anisotropic IOR Level"].default_value=.28
    elif style=="wood":
        u,v=np.meshgrid(np.linspace(0,1.,768,endpoint=False),np.linspace(0,1.,1024,endpoint=False))
        rng=np.random.default_rng(225)
        trip=u+.012*np.sin(math.tau*(1.15*v+2*u))+.005*np.sin(math.tau*(2.88*v+1.4*u))
        tone=.26*np.sin(math.tau*14*trip)+.17*np.sin(math.tau*(38*trip+.072*np.sin(math.tau*v*4)))+.095*np.sin(math.tau*93*trip)
        tone+=.112*np.cos(math.tau*(3.22*v+3.5*u))+.05*rng.normal(size=u.shape)
        rgb=np.asarray(col)[None,None,:]*(1.+tone[:,:,None])
        t=n.new("ShaderNodeTexImage");t.image=tex_image(label+" / turned linear walnut grain",rgb)
        l.new(t.outputs["Color"],p.inputs["Base Color"])
        p.inputs["Coat Weight"].default_value=.21;p.inputs["Coat Roughness"].default_value=.43
    return m

def obj(n,g,m,U=None):
    v,f=g;a=bpy.data.meshes.new(n)
    a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    layer=a.uv_layers.new(name="Portable length and grain UV")
    if U is None:
        U=np.stack(((np.arctan2(v[:,1],v[:,0])+math.pi)/math.tau,v[:,2]/128. if n.startswith('01') else v[:,2]/188.),axis=-1)
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    layer.data.foreach_set("uv",np.ascontiguousarray(U[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    return o

def design():
    heads,U=fibers()
    return [("01 / Long turned walnut grip and hidden tang","wood",wood(),None),
            ("02 / Rolled open metal ferrule","foil",ferrule(),None),
            ("03 / Narrow champagne ferrule heel band","foil",reveal(),None),
            ("04 / Captive below-lip fibre knot","root",knot(),None),
            ("05 / Dense tapered individually modeled fibre bundles","hair",heads,U)]

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC"
    return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET
    s["description"]="Turned walnut tapered face brush with densely modelled portable fiber geometry and matte satin ferrule"
    mats={
       "wood":material("01 Oiled warm walnut",(.206,.091,.044),.49,.0,"wood"),
       "foil":material("02 Brushed pale champagne metal",(.584,.389,.219),.32,.88,"metal"),
       "root":material("03 Deep soft fibre knot",(.118,.062,.044),.84,0.,"root"),
       "hair":material("04 Warm cocoa to honey fibres",(.39,.251,.16),.72,0.,"hair"),
    }
    for n,m,g,u in design():obj(n,g,mats[m],u)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H225 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    pos,i=np.unique(np.round(v,5),axis=0,return_inverse=True)
    sides=[]
    for n in sorted(set(map(len,f))):
        ix=i[np.array([t for t in f if len(t)==n])]
        e=np.stack((ix,np.roll(ix,-1,axis=1)),axis=-1).reshape(-1,2)
        e.sort(axis=1);sides.append(e)
    e,c=np.unique(np.concatenate(sides,axis=0),return_counts=True,axis=0)
    assert np.all(e[:,0]!=e[:,1])
    return int((c!=2).sum()),int(len(pos)-len(e)+len(f))

def audit(out,mode):
    s=load(out,mode);o=[x for x in s.objects if x.type=="MESH"]
    assert len(o)==len(s.objects)==5
    q={}
    for obj in o:
        v=np.array([tuple(obj.matrix_world@e.co) for e in obj.data.vertices])/M
        f=[tuple(p.vertices) for p in obj.data.polygons]
        assert np.isfinite(v).all() and len(obj.data.uv_layers) and len(obj.data.materials)
        e,chi=topology(v,f);V=vol(v,f)
        assert e==0 and V>0,(obj.name,e,V)
        k=obj.name[:2]
        q[k]=(v,chi,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False) if k!="05" else None)
        if k in ("01","05"):
            assert any(t.type=="TEX_IMAGE" and t.image and t.image.size[0]>100
                       for t in obj.data.materials[0].node_tree.nodes),obj.name
    body=q["01"];metal=q["02"];bond=q["04"];hair=q["05"]
    def cast(o,p,d):
        v,_,_,_=o[2].ray_cast(p,d,220.)
        return None if v is None else tuple(float(x) for x in v)
    assert hair[1]==2*NF,(hair[1],NF)
    assert cast(metal,(0.,0.,182.),(0,0,-1)) is None
    vals=[]
    for z in (120.13,123.10,126.02):
        for h in (0.212,1.04,1.82,2.68,3.21,4.228,4.892,5.578):
            c,w=math.cos(h),math.sin(h)
            a=cast(body,(0,0,z),(c,w,0));b=cast(metal,(0,0,z),(c,w,0))
            assert a and b,(z,h)
            vals.append(math.hypot(b[0],b[1])-math.hypot(a[0],a[1]))
    assert .13<min(vals)<.40,(min(vals),max(vals))
    # Actual measured socket axes at the narrowest relevant grip section.
    r1=cast(metal,(0,0,143.18),(1,0,0));r2=cast(metal,(0,0,143.18),(0,1,0))
    assert r1 and r2
    hv=hair[0]
    inside=hv[(hv[:,2]>142.90)&(hv[:,2]<145.87)]
    ratio=float(np.hypot(inside[:,0]/r1[0],inside[:,1]/r2[1]).max())
    assert ratio<.966 and len(inside)>NF*NS,(ratio,len(inside))
    lift=cast(bond,(0,0,160),(0,0,-1));assert lift
    min_root=float(hv[:,2].min());max_tip=float(hv[:,2].max())
    assert 142.91<min_root<143.11 and lift[2]-min_root>4.02 and 183.<max_tip<186.8
    tc=hv[hv[:,2]>181.8];edge=np.linalg.norm(tc[:,:2],axis=1)
    assert len(tc)>105 and float(np.quantile(edge,.95))<11.8
    d=np.ptp(np.concatenate([a[0] for a in q.values()]),axis=0)
    assert 35.6<d[0]<39.8 and 32.5<d[1]<36.9 and 183.<d[2]<186.8,d
    result=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,meshes=len(o),size_mm=d.tolist(),
                microbundle_closed_sphere_count_equivalent=hair[1]//2,
                modelled_bundle_count=NF,handle_tang_min_radial_gap_mm=min(vals),
                actual_root_max_fraction_of_socket_radius=ratio,root_samples=len(inside),
                actual_knot_to_lowest_fibre_mm=lift[2]-min_root,
                notes="Individual geometry bundles approximate fibre density; not a performance/strand count claim about a physical product.")
    raw=json.dumps(result,indent=2,allow_nan=False);path=out/f"audit-{mode}.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as f:f.write(raw+"\n")
    print("H225 AUDIT PASS",raw,flush=True)

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def lay(s):
    # Roll the brush onto two actual support points measured from the model.
    def pos(n):
        o=next(x for x in s.objects if x.name.startswith(n))
        return np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=float)
    A=pos("01 /");B=pos("05 /")
    def lowest(p,a):return float((-p[:,0]*math.sin(a)+p[:,2]*math.cos(a)).min())
    l=math.radians(80.);h=math.radians(90.)
    for _ in range(24):
        t=(l+h)*.5
        if lowest(B,t)>lowest(A,t):l=t
        else:h=t
    t=(l+h)*.5
    R=Matrix.Rotation(math.radians(8.5),4,"Z")@Matrix.Rotation(t,4,"Y")
    final=min(lowest(A,t),lowest(B,t))
    for o in s.objects:
        if o.type=="MESH":o.matrix_world=Matrix.Translation((0,0,-final+.00017))@R@o.matrix_world
    return math.degrees(t)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);a=lay(s)
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0,0,-.00006))
    stage=material("Studio only / charcoal moss slate",(.025,.026,.021),.92,0.,"plain")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise")
    b=n.new("ShaderNodeBump");f.inputs["Scale"].default_value=1880.
    b.inputs["Strength"].default_value=.12;b.inputs["Distance"].default_value=.000087
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for name,p,e,a,b,col in (
        ("Long side light for walnut and individual fibres",(.057,-.145,.161),20,.067,.176,(1.,.929,.850)),
        ("Warm fibre halo from rear",(.145,.128,.121),14,.098,.126,(1.,.882,.815)),
        ("Quiet metal and strand fill",(.157,-.106,.093),4.2,.062,.112,(.864,.944,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=a;d.size_y=b;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=p;aim(o,(.116,.014,.021))
    w=bpy.data.worlds.new("Studio only / grey olive ambient")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.475,.456,.449,1)
    b.inputs["Strength"].default_value=.118
    d=bpy.data.cameras.new("Fibre record");o=bpy.data.objects.new("Fibre record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.0004;d.clip_end=5.
    if view=="hero":
        o.location=(.127,-.173,.227);aim(o,(.089,.013,.010));d.ortho_scale=.216
    else:
        o.location=(.194,-.103,.106);aim(o,(.153,.022,.018));d.ortho_scale=.089
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.37
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H225 RENDER COMPLETE",dst,"support pose degrees",round(a,3),flush=True)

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
