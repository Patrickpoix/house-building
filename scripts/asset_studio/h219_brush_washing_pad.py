"""H219 Tula / handheld brush-washing palette; original dressing/sink accessory.
Layout references: Real Techniques' Miracle handheld palette, Sigma's Palmat.
https://realtechniques.com/products/miracle-brush-cleansing-palette
https://sigmabeauty.com/products/sigma-palmat
No bristle-cleaning, thermal, material-safety or sanitation performance claims.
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

ASSET="H219"
STEM="h219-tula-brush-washing-pad"
M=.001
SPILL_Y=(-43.,-37.,-31.,-24.,-17.,-10.,-3.,4.,10.,17.,24.,31.)
DOME=[]
for row,y in enumerate((11.,18.4,25.8,33.2)):
    for side in (-1,1):
        for col in range(5):
            x=side*(9.6+col*6.76+.66*(row%2))
            rd=1.88+.10*row+.09*col
            h=1.40+.13*row+.075*col
            DOME.append((x,y+.25*math.sin(col*1.4),rd,h))

def signed_volume(v,f):
    ans=0.
    for n in sorted({len(p) for p in f}):
        idx=np.array([p for p in f if len(p)==n])
        a=v[idx[:,0]]
        for k in range(1,n-1):ans+=np.einsum("ij,ij->",a,np.cross(v[idx[:,k]],v[idx[:,k+1]]))
    return float(ans/6.)

def mdata(V,F):
    v=np.asarray(V,float);f=list(map(tuple,F))
    if signed_volume(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def grid(u,v):
    return (51.5*u*(1-.191*np.abs(v)**8*np.abs(u)**8)*(1.-.065*v),
            48.2*v*(1.-.151*np.abs(u)**8*np.abs(v)**8))

def stk(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

def path(y):
    return .055*(np.asarray(y)+12.)

def surface(x,y,u,v):
    # Central uninterrupted channel lies below both scrubbing fields.
    cy=path(y)
    gutter=.677*np.exp(-((x-cy)/4.12)**2)
    lip=.69*np.clip((-y-36.)/12.2,0.,1.)**2*np.exp(-((x-cy)/8.0)**4)
    edge=1.53*np.abs(u)**12+1.10*np.clip((y-36.5)/12.,0.,1.)**3
    z=22.38+.030*y+.00136*x*x-gutter-lip+edge
    for x0,y0,r,h in DOME:
        q=((x-x0)/r)**2+((y-y0)/r)**2
        z+=h*np.maximum(0.,1.-q)**2
    E=np.clip((np.abs(x-cy)-5.7)/5.,0.,1.)**2*np.clip((45.1-np.abs(x))/6.,0.,1.)**2
    w=np.clip((np.abs(x-cy)-6.)/43.,0.,1.)
    broad=np.where(x<cy,1.,0.)
    # Rounded sweep ridges: broad wash field left; finer staggered rinse field right.
    for i,y0 in enumerate((-31.,-25.,-19.,-13.,-7.,-1.,5.)):
        travel=2.17*w*w+.89*np.sin(3.1*w+i*.6)*w
        zp=y0+travel+np.where(broad>.5,0.,1.36+.46*np.sin(.85*i))
        width=np.where(broad>.5,1.67,1.37)
        t=(y-zp)/width
        h=np.where(broad>.5,1.91+.14*np.cos(.8*i),1.29+.13*np.cos(i*.8))
        z+=E*h*np.maximum(0.,1.-t*t)**2
    return z

def quilt(top,bot,ease=.63):
    ny,nx,_=top.shape;n=nx*ny
    vv=np.concatenate((top.reshape(n,3),bot.reshape(n,3)))
    ids=np.arange(n).reshape(ny,nx)
    I=ids[:-1,:-1].ravel();J=ids[:-1,1:].ravel()
    K=ids[1:,1:].ravel();L=ids[1:,:-1].ravel()
    f=np.concatenate((np.stack((I,J,K,L),axis=-1),np.stack((L+n,K+n,J+n,I+n),axis=-1))).tolist()
    edge=np.array(list(range(nx))+[i*nx+nx-1 for i in range(1,ny)]+list(range(n-2,n-nx-1,-1))+
                  [i*nx for i in range(ny-2,0,-1)])
    ez=len(edge);p=vv[edge];b=vv[edge+n]
    d=p[:,:2]-np.mean(p[:,:2],axis=0)
    d/=np.linalg.norm(d,axis=1)[:,None]
    loops=[edge]
    for mid,sh in ((.17,1.),(.75,.91)):
        A=(1.-mid)*p+mid*b
        A[:,:2]+=ease*sh*d
        loops.append(np.arange(len(vv),len(vv)+ez))
        vv=np.concatenate((vv,A))
    loops.append(edge+n)
    for a,b in zip(loops,loops[1:]):
        for i in range(ez):
            j=(i+1)%ez
            f.append((a[j],a[i],b[i],b[j]))
    return mdata(vv,f)

def panel():
    u,v=np.meshgrid(np.linspace(-1.,1.,205),np.linspace(-1.,1.,191))
    x,y=grid(u,v)
    top=surface(x,y,u,v)
    bot=19.20+.018*y+.00032*x*x+.19*(np.abs(u)**16+np.abs(v)**16)-.26*np.clip((-y-37.)/11.2,0.,1.)**2
    return quilt(stk(x,y,top),stk(x,y,bot),.58)

def bridge():
    u,v=np.meshgrid(np.linspace(-1.,1.,111),np.linspace(-1.,1.,43))
    x=32.6*u*(1.-.089*np.abs(u)**6*np.abs(v)**8)
    y=21.35*v*(1.-.125*np.abs(u)**7*np.abs(v)**8)
    mid=1.20+19.19*np.abs(u)**2.92+.85*np.abs(u)**7+.234*v*v
    lo=mid-1.16+.09*(np.abs(u)**18+np.abs(v)**18)
    hi=mid+1.21-.12*(np.abs(u)**18+np.abs(v)**18)
    return quilt(stk(x,y,hi),stk(x,y,lo),.40)

def hanger():
    t=np.linspace(0.,math.tau,112,endpoint=False)
    ri=4.26
    rr=((21.09,7.18),(21.27,7.75),(21.75,8.14),(22.33,8.24),(23.65,8.24),
        (24.22,7.90),(24.62,7.42),(24.72,5.01),(24.61,4.52),(24.36,4.32),
        (24.06,ri),(21.88,ri),(21.53,4.36),(21.26,4.60),(21.09,4.98))
    v=np.concatenate([stk(r*np.cos(t),53.4+r*np.sin(t),np.full(len(t),z)) for z,r in rr]);f=[]
    n=len(t)
    for i in range(len(rr)):
        k=(i+1)%len(rr)
        for j in range(n):
            q=(j+1)%n
            f.append((i*n+j,i*n+q,k*n+q,k*n+j))
    return mdata(v,f)

def design():
    return [("01 / Main molded tray, open spillway and twin wash fields","clay",panel()),
            ("02 / Two-finger open silicone sleeve","grip",bridge()),
            ("03 / Pass-through hanging eyelet","clay",hanger())]

def matte(n,c,r):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Specular IOR Level"].default_value=.34
    return m

def obj(name,p,mat):
    v,f=p;m=bpy.data.meshes.new(name)
    m.from_pydata((v*M).tolist(),[],f);m.update()
    m.materials.append(mat)
    uv=m.uv_layers.new(name="Portable planar UV")
    for poly in m.polygons:
        poly.use_smooth=True
        for i in poly.loop_indices:
            a=m.loops[i].vertex_index
            uv.data[i].uv=(float((v[a,0]+57.)/114.),float((v[a,1]+50.)/113.))
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o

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
    s["asset_id"]=ASSET
    s["purpose"]="Two-zone handheld makeup brush wash aid with open finger sleeve and runoff channel"
    mats={"clay":matte("01 Matte fired-clay silicone",(.371,.100,.064),.58),
          "grip":matte("02 Warm cinnamon silicone grip",(.297,.078,.050),.62)}
    for name,k,p in design():obj(name,p,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H219 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        wipe();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def edges(v,f):
    seen={};ids=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in seen:seen[k]=len(seen)
        ids.append(seen[k])
    e=Counter()
    for face in f:
        q=[ids[i] for i in face]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(n!=2 for n in e.values())

def audit(out,mode):
    s=load(out,mode);o=[m for m in s.objects if m.type=="MESH"]
    assert len(o)==len(s.objects)==3
    q={}
    for a in o:
        v=np.array([tuple(a.matrix_world@i.co) for i in a.data.vertices])/M
        f=[tuple(p.vertices) for p in a.data.polygons]
        assert len(v)>20 and np.isfinite(v).all() and len(a.data.uv_layers) and len(a.data.materials)
        e=edges(v,f);vol=signed_volume(v,f);assert e==0 and vol>0.,(a.name,e,vol)
        q[a.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    base=q["01"];grip=q["02"];eye=q["03"]
    def ray(item,pt,dr):
        hit,_,_,_=item[1].ray_cast(pt,dr,150.)
        return None if hit is None else tuple(float(z) for z in hit)
    dsz=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 105.8<dsz[0]<108.8 and 108.0<dsz[1]<111.1 and 26.5<dsz[2]<30.0,dsz
    valley=[];runnel=[]
    for y in SPILL_Y:
        x=float(path(y))
        h=ray(base,(x,y,35),(0,0,-1))
        b=ray(base,(x,y,0),(0,0,1))
        assert h and b
        valley.append(h[2]);assert h[2]-b[2]>1.48,(x,y,h,b)
        for d in (-1,1):
            ht=ray(base,(x+d*5.35,y,35),(0,0,-1));assert ht
            runnel.append(ht[2]-h[2])
    steps=np.diff(valley)
    assert float(steps.min())>.155 and float(valley[-1]-valley[0])>2.16,(valley,steps)
    assert min(runnel)>.42,(valley,runnel)
    lip=ray(base,(float(path(-46.)), -46., 35),(0,0,-1))
    assert lip and lip[2]<valley[0]-.11,(lip,valley[0])
    # Probe the actual molded raised surfaces, rather than only the analytic recipe.
    nubs=[]
    for i in (0,4,12,19,22,28,34,39):
        x,y,*_=DOME[i]
        top=ray(base,(x,y,35),(0,0,-1))
        ref=ray(base,(x,y+3.,35),(0,0,-1))
        assert top and ref
        nubs.append(top[2]-ref[2])
    assert min(nubs)>1.00,nubs
    waves=[]
    for x,broad in ((-24,True),(24,False)):
        z=-13.
        for k in range(6):
            w=np.clip((abs(x-float(path(z)))-6.)/43.,0.,1.)
            z=-13.+2.17*w*w+.89*math.sin(3.1*w+3*.6)*w+(0. if broad else 1.36+.46*math.sin(.85*3))
        peak=ray(base,(x,z,35),(0,0,-1))
        tr=ray(base,(x,z+2.40,35),(0,0,-1));assert peak and tr
        waves.append(peak[2]-tr[2])
    assert waves[0]>1.58 and waves[1]>1.03,waves
    clear=[]
    # Rigid nominal two-finger digital witness, not a sizing or hygiene claim.
    for off in (-8.10,8.10):
        for a in np.arange(32)*math.tau/32:
            x=off+7.10*math.cos(a);z=10.88+7.14*math.sin(a)
            assert ray(base,(x,-31,z),(0,1,0)) is None
            assert ray(grip,(x,-31,z),(0,1,0)) is None
            for y in (-17.8,-9.8,0,9.8,17.8):
                flo=ray(grip,(x,y,z),(0,0,-1));roof=ray(base,(x,y,z),(0,0,1))
                assert flo is not None and roof is not None,(x,y,z,flo,roof)
                clear.append(min(z-flo[2],roof[2]-z))
    assert min(clear)>.37, min(clear)
    roots=[]
    for x in (-31.2,31.2):
        shell_top=ray(base,(x,0.,35.),(0,0,-1))
        shell_bottom=ray(base,(x,0.,1.),(0,0,1))
        ear=ray(grip,(x,0.,35.),(0,0,-1))
        assert shell_top and shell_bottom and ear
        assert shell_bottom[2]+.20<ear[2]<shell_top[2]-.70,(x,shell_top,shell_bottom,ear)
        roots.append(ear[2]-shell_bottom[2])
    hole_clear=[]
    for a in np.arange(36)*math.tau/36:
        c,h=math.cos(a),math.sin(a)
        p=(3.96*c,53.4+3.96*h,36)
        assert ray(eye,p,(0,0,-1)) is None
        assert ray(base,p,(0,0,-1)) is None
        e=ray(eye,(5.44*c,53.4+5.44*h,36),(0,0,-1));assert e
        hole_clear.append(e[2])
    data=dict(mode=mode,app=bpy.app.version_string,asset=ASSET,mesh_parts=len(o),
              size_mm=dsz.tolist(),retained_true_drain_drop_mm=valley[-1]-lip[2],
              minimum_trough_side_relief_mm=min(runnel),broad_wash_ridge_mm=waves[0],
              small_rinse_ridge_mm=waves[1],minimum_sampled_nub_height_mm=min(nubs),
              two_finger_witness_radial_samples=64,two_finger_witness_min_static_gap_mm=min(clear),
              sleeve_mount_root_overlaps_mm=roots,hanging_eyelet_through_samples=len(hole_clear),
              notes="Passive millimetre geometry only; no claims about cleaning, comfort for all hands, or heat compatibility.")
    raw=json.dumps(data,indent=2,allow_nan=False);dest=out/f"audit-{mode}.json"
    if not dest.exists():
        with dest.open("x",encoding="utf-8") as h:h.write(raw+"\n")
    print("H219 AUDIT PASS",raw,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    target=out/f"{mode}-{view}-{size}.png"
    if target.exists():raise FileExistsError(target)
    s=load(out,mode)
    if view=="detail":
        # Stage only: put the edge down and reveal both openings of the sleeve.
        rot=Matrix.Rotation(math.radians(102.),4,"Y")
        ms=[o for o in s.objects if o.type=="MESH"]
        z=min((rot@o.matrix_world@v.co).z for o in ms for v in o.data.vertices)
        for o in ms:o.matrix_world=Matrix.Translation((0.,0.,-z+.00019))@rot@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.0,location=(0,0,-.00007))
    bg=matte("STUDIO ONLY / blue-black charcoal slate",(.021,.023,.026),.92)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1480.;b.inputs["Strength"].default_value=.15
    b.inputs["Distance"].default_value=.00010
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    zz=.020 if view=="hero" else .048
    for name,xyz,watts,width,height,color in (
        ("Loft side highlight",(-.140,-.091,.195),18,.084,.185,(1.,.925,.842)),
        ("Cooler opposite rim",(.132,.114,.150),14,.109,.102,(.870,.944,1.)),
        ("Quiet low front",(.041,-.131,.107),5,.063,.153,(1.,.931,.868)),
    ):
        d=bpy.data.lights.new(name,"AREA")
        d.shape="RECTANGLE";d.energy=watts;d.size=width;d.size_y=height;d.color=color
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=xyz;aim(o,(0,.003,zz))
    w=bpy.data.worlds.new("STUDIO ONLY / dark tinted loft");w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.42,.435,.467,1)
    b.inputs["Strength"].default_value=.105
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.0006;d.clip_end=5.
    if view=="hero":
        o.location=(.097,-.169,.221);aim(o,(.0,.004,.015));d.ortho_scale=.161
    else:
        o.location=(-.161,-.147,.145);aim(o,(.000,.005,.050));d.ortho_scale=.174
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.009
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.24
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(target);bpy.ops.render.render(write_still=True)
    print("H219 RENDER COMPLETE",target,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?");p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",args.rev) and int(args.rev[1:])>0
    assert (args.project/"DOT_TASK.md").is_file()
    out=args.project.resolve()/"assets"/"Studio"/ASSET/args.rev
    if args.task=="build":
        assert not args.mode and not args.view;build(out)
    elif args.task=="audit":
        assert args.mode and not args.view;audit(out,args.mode)
    else:
        assert args.mode and args.view and 480<=args.size<=4096 and 8<=args.samples<=256
        render(out,args.mode,args.view,args.size,args.samples)
