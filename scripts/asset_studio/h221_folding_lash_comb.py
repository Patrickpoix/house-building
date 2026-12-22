"""H221 Pebble / fold-in eyelash comb, unbranded dressing accessory.
The references establish folding and storage conventions only, not copied design:
https://tweezerman.com/products/folding-ilashcomb-black
https://jatai.net/products/seki-edge-folding-lash-pin-comb-ss-603
Neutral matte fig handle, almond comb spine, rounded satin steel pins.
No claim about human use, medical use, latching or safety certification.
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
ASSET="H221";STEM="h221-pebble-folding-lash-comb";M=.001
ZA=11.64
TEETH=23
XS=tuple(-41.25+1.37*n for n in range(TEETH))

def vol(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        ix=np.array([i for i in f if len(i)==n])
        for j in range(1,n-1):
            ans+=np.einsum("ij,ij->",v[ix[:,0]],np.cross(v[ix[:,j]],v[ix[:,j+1]]))
    return float(ans/6.)

def md(v,f):
    v=np.asarray(v,dtype=float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[q[::-1] for q in f]
    return v,f

def merge(parts):
    a=[];g=[]
    for v,f in parts:
        n=len(a);a.extend(v);g.extend(tuple(n+j for j in p) for p in f)
    return md(a,g)

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def shape(x,cy,w,lo,hi,n=56,r=.72):
    a=np.arange(n)*math.tau/n;c,s=np.cos(a),np.sin(a)
    z=(hi+lo)*.5+(hi-lo)*.5*np.sign(s)*np.abs(s)**r
    y=cy+w*np.sign(c)*np.abs(c)**r
    return stack(np.full(n,x),y,z)

def loft(loops,closed=False):
    v=np.concatenate(loops);n=len(loops[0]);f=[]
    for i in range(len(loops) if closed else len(loops)-1):
        j=(i+1)%len(loops)
        for k in range(n):
            q=(k+1)%n;f.append((i*n+k,i*n+q,j*n+q,j*n+k))
    if not closed:
        f.append(tuple(range(n-1,-1,-1)));f.append(tuple(range(len(v)-n,len(v))))
    return md(v,f)

def lathe_y(P,closed=False,n=80):
    a=np.arange(n)*math.tau/n
    return loft([stack(r*np.cos(a),np.full(n,y),ZA+r*np.sin(a)) for y,r in P],closed)

def base():
    return loft([shape(x,0.,w,l,h) for x,w,l,h in (
        (-4.4,1.58,.78,1.62),(-4.02,3.12,.48,1.97),(-3.05,4.60,.25,2.13),
        (-1.25,5.57,.19,2.14),(3.02,5.98,.17,2.15),(11.40,6.10,.16,2.15),
        (26.2,6.08,.16,2.15),(45.83,5.96,.16,2.15),(64.55,6.13,.17,2.15),
        (81.20,6.20,.19,2.15),(90.22,5.64,.31,2.20),(94.18,4.03,.71,2.26),
        (95.58,2.61,1.11,2.33),(96.08,1.22,1.53,2.24))])

def rail(s):
    return loft([shape(x,s*c,w,l,h) for x,c,w,l,h in (
        (2.49,4.58,.87,3.09,10.70),(2.81,4.59,1.06,2.70,10.89),(3.57,4.62,1.39,2.23,11.19),
        (4.84,4.68,1.45,1.92,11.27),(7.67,4.71,1.48,1.95,11.35),
        (14.22,4.70,1.47,1.95,11.11),(28.45,4.66,1.45,1.95,10.85),
        (42.91,4.61,1.43,1.94,10.50),(52.04,4.59,1.43,1.98,10.21),
        (59.31,4.46,1.37,2.05,8.35),(62.52,4.21,1.12,2.10,7.24))])

def tail():
    return loft([shape(x,0.,w,l,h) for x,w,l,h in (
        (51.5,2.78,2.14,7.16),(52.7,3.57,2.06,8.03),(55.0,4.79,2.04,8.95),
        (59.3,5.93,2.04,9.44),(66.8,6.01,2.05,9.46),(78.6,6.14,2.06,9.37),
        (85.39,6.02,2.13,9.08),(89.38,5.68,2.16,8.68),(92.76,4.95,2.23,7.95),
        (94.79,3.32,2.28,6.89),(95.74,1.90,2.47,5.44),(96.13,.72,3.31,4.31))])

def cheek(side):
    return lathe_y([(side*y,r) for y,r in ((3.19,1.50),(3.22,1.33),(3.45,1.29),(5.72,1.29),
                   (5.83,1.34),(5.88,1.48),(5.88,3.28),(5.70,3.80),(5.49,4.02),
                   (5.19,4.18),(3.53,4.18),(3.26,4.02),(3.19,3.65))],True)

def rotor():
    return lathe_y(((-2.61,1.52),(-2.54,1.36),(-2.26,1.31),(2.26,1.31),(2.54,1.36),(2.61,1.52),
                    (2.61,3.15),(2.52,3.52),(2.26,3.79),(-2.26,3.79),(-2.52,3.52),(-2.61,3.15)),True)

def spine():
    return loft([shape(x,0,w,l,h) for x,w,l,h in (
        (-43.52,.92,10.18,12.69),(-43.23,1.48,9.86,13.08),(-42.65,1.94,9.61,13.19),
        (-41.02,2.13,9.45,13.23),(-35.20,2.16,9.52,13.54),(-26.50,2.16,9.33,13.58),
        (-18.31,2.14,9.14,13.43),(-11.12,2.02,8.96,13.30),(-7.32,1.84,8.33,13.11),
        (-5.48,1.78,8.26,13.0),(-3.82,1.85,8.97,13.09),(-2.88,1.94,9.51,13.34))])

def tooth(i):
    x=XS[i];n=40;A=np.arange(n)*math.tau/n
    t=i/(TEETH-1);z=19.84+.66*math.sin(math.pi*t)
    ss=(t-.5)*.35
    rr=((12.43,.299,0.),(12.61,.359,0.),(13.30,.374,.01),(14.28,.353,.09),
        (17.02,.298,.46),(z-.51,.230,.98),(z-.27,.217,1.0),
        (z-.13,.176,1.0),(z-.046,.114,1.0),(z,.049,1.0))
    return loft([stack(x+ss*a+r*np.cos(A),.094*math.sin(t*math.tau)*a+r*np.sin(A),np.full(n,h))
                 for h,r,a in rr])

def axle():
    return lathe_y(((-6.45,.82),(-6.42,1.31),(-6.35,1.59),(-6.21,1.69),(-6.07,1.68),
                    (-5.96,1.48),(-5.89,1.147),(-5.64,1.09),(5.64,1.09),(5.89,1.147),
                    (5.96,1.48),(6.07,1.68),(6.21,1.69),(6.35,1.59),(6.42,1.31),(6.45,.82)))

def washer(s):
    return lathe_y([(s*y,r) for y,r in ((5.79,1.258),(5.93,1.27),(5.95,1.34),(5.95,2.45),
                   (5.90,2.54),(5.80,2.54),(5.74,2.44),(5.74,1.31))],True)

def design():
    return [
        ("01 / Guard floor and continuous heel","fig",base()),
        ("02 / Guard side rail left","fig",rail(-1)),
        ("02 / Guard side rail right","fig",rail(1)),
        ("03 / Soft chamfer thumb handle","grip",tail()),
        ("04 / Fixed sleeved hinge ear left","fig",cheek(-1)),
        ("04 / Fixed sleeved hinge ear right","fig",cheek(1)),
        ("05 / Revolving true-bore almond hinge barrel","bone",rotor()),
        ("06 / Swept almond comb backbone","bone",spine()),
        ("07 / Twenty-three rounded steel comb teeth","steel",merge([tooth(i) for i in range(TEETH)])),
        ("08 / Machined satin pin","brass",axle()),
        ("09 / Axle washer left","steel",washer(-1)),
        ("09 / Axle washer right","steel",washer(1)),
    ]

PALETTE={
    "fig":("01 Matte warm fig travel shell",(.164,.071,.078),.62,.0),
    "grip":("02 Dark satin fig thumb grip",(.111,.043,.048),.67,.0),
    "bone":("03 Almond-coloured precision spine",(.548,.410,.296),.44,.0),
    "steel":("04 Soft unplated steel",(.62,.603,.558),.27,.89),
    "brass":("05 Champagne turned pivot",(.549,.368,.195),.32,.84),
}

def mat(n,c,r,m):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1.);a.use_nodes=True
    b=a.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*c,1.)
    b.inputs["Metallic"].default_value=m;b.inputs["Roughness"].default_value=r
    return a

def obj(name,data,mat):
    v,f=data;m=bpy.data.meshes.new(name)
    m.from_pydata((v*M).tolist(),[],f);m.update();m.materials.append(mat)
    layer=m.uv_layers.new(name="Portable UV")
    for p in m.polygons:
        p.use_smooth=True
        for i in p.loop_indices:
            ix=m.loops[i].vertex_index
            layer.data[i].uv=(float((v[ix,0]+45.)/144.),float((v[ix,2]+.32)/23.))
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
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
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET
    s["pose"]="Open reference. Head folds about Y through 180 degrees into the U guard."
    mats={k:mat(*values) for k,values in PALETTE.items()}
    for n,t,p in design():
        o=obj(n,p,mats[t])
        if n[:2] in ("05","06","07"):o["rotates_about_hinge"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H221 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def boundary(v,f):
    ids={};q=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in ids:ids[k]=len(ids)
        q.append(ids[k])
    e=Counter()
    for p in f:
        z=[q[i] for i in p]
        for i,j in zip(z,z[1:]+z[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(k!=2 for k in e.values())

def audit(out,mode):
    s=load(out,mode);a=[o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==len(a)==12
    table={}
    for o in a:
        v=np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and o.data.materials
        e=boundary(v,f);v0=vol(v,f)
        assert e==0 and v0>0,(o.name,e,v0)
        table[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(prefix):
        v=[a for n,a in table.items() if n.startswith(prefix)]
        assert len(v)==1,(prefix,len(v))
        return v[0]
    def ray(a,p,d):
        q,_,_,flag=a[1].ray_cast(p,d,175.)
        return None if q is None else (tuple(float(i) for i in q),float(flag))
    base=get("01 /");left=get("02 / Guard side rail left");right=get("02 / Guard side rail right")
    ear1=get("04 / Fixed sleeved hinge ear left");ear2=get("04 / Fixed sleeved hinge ear right")
    rotor=get("05 /");spine=get("06 /");teeth=get("07 /");shaft=get("08 /")
    wl=get("09 / Axle washer left");wr=get("09 / Axle washer right")
    axial=[]
    for y,o in ((-5.81,wl),(-5.5,ear1),(-4.1,ear1),(-1.9,rotor),(0.,rotor),(1.9,rotor),
                (4.1,ear2),(5.5,ear2),(5.81,wr)):
        for t in np.arange(48)*math.tau/48:
            d=(math.cos(t),0.,math.sin(t))
            rin=ray(o,(0.,y,ZA),d)
            rshaft=ray(shaft,(0.,y,ZA),d)
            assert rin and rshaft,(y,t)
            axial.append(rin[1]-rshaft[1])
    assert .11<min(axial)<.25,(min(axial),max(axial))
    floor=[ray(base,(x,0.,25.),(0,0,-1))[0][2] for x in (3.,8.,16.,24.,36.,43.2)]
    walls=[]
    for x in (6.,9.,14.,20.,27.,35.,43.):
        for wall,d in ((left,-1),(right,1)):
            p=ray(wall,(x,0.,6.),(0,d,0))
            assert p and p[1]>3.14
            walls.append(p[1])
    moving=np.concatenate([rotor[0],spine[0],teeth[0]])
    assert moving[:,0].min()<-43.4
    max_center_y=float(np.abs(moving[:,1]).max())
    lateral=min(min(walls),abs(float(ear1[0][:,1].max())),float(ear2[0][:,1].min()))-max_center_y
    assert lateral>.48,lateral
    base_floor=max(float(base[0][base[0][:,0]<45,2].max()),max(floor))
    sweep=[];tail_gap=[]
    for angle in np.linspace(0.,math.pi,181):
        c,h=math.cos(angle),math.sin(angle)
        x=moving[:,0]*c+(moving[:,2]-ZA)*h
        z=ZA-moving[:,0]*h+(moving[:,2]-ZA)*c
        sweep.append(float(z.min()-base_floor))
        tail_gap.append(float(get("03 /")[0][:,0].min()-x.max()))
    assert min(sweep)>.58 and min(tail_gap)>7.5,(min(sweep),min(tail_gap))
    retained=2*ZA-teeth[0][teeth[0][:,2]>18.95,2]
    lip_tops=[ray(board,(x,y,20.),(0,0,-1))[0][2] for board,y in ((left,-4.59),(right,4.59))
              for x in (11.12,17.5,23.3,31.,36.5,41.7)]
    cover=min(lip_tops)-float(retained.max())
    assert cover>6.02,cover
    inter=[]
    for i,x in enumerate(XS):
        mid=ray(teeth,(x,-5.,16.12),(0,1,0));assert mid is not None
        root=ray(teeth,(x,0.,10.9),(0,0,1))
        h=ray(spine,(x,0.,34.),(0,0,-1))
        assert root is not None and h is not None and h[0][2]-root[0][2]>.60
        if i:
            x0=(XS[i-1]+x)*.5
            assert ray(teeth,(x0,-6.,16.22),(0,1,0)) is None
            r=ray(teeth,(x0,0.,16.22),(1,0,0));l=ray(teeth,(x0,0.,16.22),(-1,0,0))
            assert r and l
            inter.append(r[1]+l[1])
    assert min(inter)>.69,inter
    dims=np.ptp(np.concatenate([p[0] for p in table.values()]),axis=0)
    assert 139.4<dims[0]<139.9 and 12.7<dims[1]<13.1 and 20.2<dims[2]<20.6,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,parts=len(a),size_mm=dims.tolist(),
           real_teeth=TEETH,smallest_tested_tooth_gap_mm=min(inter),pin_min_radial_clearance_mm=min(axial),
           head_min_guard_lateral_clearance_mm=lateral,sweep_poses=len(sweep),sweep_min_floor_clearance_mm=min(sweep),
           sweep_min_rear_clearance_mm=min(tail_gap),closed_tip_depth_below_guard_mm=cover,
           note="Use default open pose; rigid virtual folding check, no latch, no practical eye-use or safety certification.")
    raw=json.dumps(r,indent=2,allow_nan=False);dest=out/f"audit-{mode}.json"
    if not dest.exists():
        with dest.open("x",encoding="utf8") as f:f.write(raw+"\n")
    print("H221 AUDIT PASS",raw,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    if dest.exists():raise FileExistsError(dest)
    s=load(out,mode)
    if view in ("detail","closed"):
        p=Vector((0.,0.,ZA*M))
        pose=Matrix.Translation(p)@Matrix.Rotation(math.radians(113 if view=="detail" else 180),4,"Y")@Matrix.Translation(-p)
        objects=[o for o in s.objects if o.name[:2] in ("05","06","07")]
        assert len(objects)==3
        for o in objects:o.matrix_world=pose@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.0,location=(0,0,.00001))
    bg=mat("STUDIO ONLY / warm charcoal stone",(.029,.021,.024),.94,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise")
    f.inputs["Scale"].default_value=1830.
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.13;b.inputs["Distance"].default_value=.000085
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,e,w,h,c in (
        ("Warm soft side",(-.035,-.131,.142),15.5,.074,.208,(1.,.939,.874)),
        ("Polished tooth return",(.017,.117,.116),12.2,.184,.066,(.894,.945,1.)),
        ("Satin hinge fill",(.130,-.091,.086),5.5,.089,.104,(1.,.936,.894)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(.026,.0,.013))
    world=bpy.data.worlds.new("STUDIO ONLY / dim dressing-room fill");world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.47,.448,.452,1)
    b.inputs["Strength"].default_value=.13
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.00045;d.clip_end=4
    if view=="hero":
        o.location=(.072,-.142,.123);aim(o,(.026,.0,.009));d.ortho_scale=.167
    elif view=="detail":
        o.location=(.065,-.139,.110);aim(o,(.025,0.,.025));d.ortho_scale=.121
    else:
        o.location=(.082,-.124,.168);aim(o,(.046,0.,.009));d.ortho_scale=.132
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for p in pref.devices:p.use=p.type=="OPTIX" and "RTX" in p.name
    assert any(p.use for p in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.14
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
    print("H221 RENDER COMPLETE",dest,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","closed"),nargs="?")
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
