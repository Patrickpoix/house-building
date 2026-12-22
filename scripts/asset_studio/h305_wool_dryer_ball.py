"""H305 warm-oat felted wool dryer ball, one reusable asset.

Build: -- build r01 --project <actual house-building root>
Render: -- render r01 --project <root> --view hero|detail|pair
Use --format glb to review the actual portable mesh, not a Blender-only hair system.
"""
import argparse
import json
from math import cos, pi, sin
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient, studio

ID="H305"
N_FIBERS=4800
RADII=np.array([.0368,.0362,.0363])
AX=np.array([.378,.412,.829])
AY=np.array([.933,-.353,.075])

def radial(n):
    # Compression contours of matted wool, not age damage or wrapped yarn.
    n=np.asarray(n)
    w=n@AX; u=n@AY
    p=n[...,0];q=n[...,1];r=n[...,2]
    lumps=.00044*np.sin(8*w+1.7)*np.cos(6.7*u-.88)+.00030*np.sin(12*r+4.6*p*q)*np.cos(10.3*q)
    lumps+=.000064*np.sin(41*w+6*q)*np.sin(37*u-1.4)*np.cos(27*r+.3)
    return RADII+lumps[...,None]

def surface(n):
    return radial(n)*n

POLE=abs(float(surface(np.array((0.,0.,-1.)))[2]))

def core_mesh():
    m,n=136,180
    v=[(0,0,0)];f=[];uv=[]
    for i in range(1,m):
        lat=-pi/2+pi*i/m
        for j in range(n):
            a=2*pi*j/n
            p=surface(np.array((cos(lat)*cos(a),cos(lat)*sin(a),sin(lat))))
            v.append((float(p[0]),float(p[1]),float(p[2]+POLE)))
    v.append((0,0,float(surface(np.array((0.,0.,1.)))[2]+POLE)))
    for j in range(n):
        f.append((0,1+(j+1)%n,1+j));uv.append((((j+.5)/n,0),((j+1)/n,1/m),(j/n,1/m)))
    for i in range(m-2):
        for j in range(n):
            a=1+i*n+j;b=1+i*n+(j+1)%n
            f.append((a,b,b+n,a+n))
            uv.append(((j/n,(i+1)/m),((j+1)/n,(i+1)/m),((j+1)/n,(i+2)/m),(j/n,(i+2)/m)))
    for j in range(n):
        off=1+(m-2)*n
        f.append((len(v)-1,off+j,off+(j+1)%n))
        uv.append((((j+.5)/n,1),(j/n,(m-1)/m),((j+1)/n,(m-1)/m)))
    # Exact asset pivot on the accessible floor; account for any compression
    # minimum not at the mathematical pole.
    shift=-min(p[2] for p in v)
    return [(x,y,z+shift) for x,y,z in v],f,uv,shift

def unit(v):
    return v/np.linalg.norm(v)

def fiber_mesh(ground_shift):
    v=[];f=[];uv=[];mat=[];proof=[]
    rng=np.random.default_rng(305013)
    nsteps, ns=8,5
    golden=pi*(3.-np.sqrt(5))
    for i in range(N_FIBERS):
        z=1.-2*(i+.50+rng.uniform(-.35,.35))/N_FIBERS
        a=i*golden+rng.uniform(-.013,.013)
        x=np.sqrt(1-z*z)*cos(a);y=np.sqrt(1-z*z)*sin(a)
        normal=np.array([x,y,z])
        if z<-.975:
            continue
        u0=unit(np.cross(normal,np.array([0.,0.,1.])))
        v0=np.cross(normal,u0)
        dangle=rng.uniform(0.,2*pi)
        direction=cos(dangle)*u0+sin(dangle)*v0
        cross=np.cross(normal,direction)
        length=rng.uniform(.00082,.00295)
        width=rng.uniform(.000015,.000026)
        rise=rng.uniform(.00017,.00066)
        tail=.00013 if rng.random()<.14 else -.00014
        phase=rng.uniform(0.,2*pi)
        t=np.linspace(0.,1.,nsteps)
        curve_amp=rng.uniform(.00006,.00022)
        pts=[]
        for w in t:
            side=curve_amp*(sin(2*pi*w+phase)-sin(phase))
            n=unit(normal+(length*(w-.5)*direction+side*cross)/.0365)
            h=(-.00018*(1-w)+tail*w+rise*sin(pi*w)**1.45
               +.000055*sin(4*pi*w)*sin(pi*w))
            pts.append(surface(n)+n*h+np.array([0.,0.,POLE+ground_shift]))
        cols=[];offset=len(v)
        shade_roll=rng.random()
        shade=0 if shade_roll<.56 else (1 if shade_roll<.94 else 2)
        for row,(t0,p) in enumerate(zip(t,pts)):
            axis=unit(pts[min(nsteps-1,row+1)]-pts[max(0,row-1)])
            u1=unit(np.cross(axis,normal))
            v1=np.cross(axis,u1)
            taper=width*(.53+.49*sin(pi*t0)**.66)*(1-.22*t0)
            for j in range(ns):
                a=2*pi*j/ns
                v.append(tuple(p+taper*(cos(a)*u1+sin(a)*v1)))
        ff=[tuple(offset+j for j in range(ns-1,-1,-1))]
        for m in range(nsteps-1):
            ix=offset+m*ns
            for j in range(ns):
                k=(j+1)%ns
                ff.append((ix+j,ix+k,ix+ns+k,ix+ns+j))
        ff.append(tuple(offset+(nsteps-1)*ns+j for j in range(ns)))
        f.extend(ff);mat.extend([shade]*len(ff))
        def cap_uv(positions, y0):
            return tuple((.5+.16*cos(2*pi*(j%ns)/ns),y0+.06*sin(2*pi*(j%ns)/ns)) for j in positions)
        uv.append(cap_uv(range(ns-1,-1,-1),.73))
        for m in range(nsteps-1):
            for j in range(ns):
                a,b=j/ns,(j+1)/ns
                lo,hi=.58*m/(nsteps-1),.58*(m+1)/(nsteps-1)
                uv.append(((a,lo),(b,lo),(b,hi),(a,hi)))
        uv.append(cap_uv(range(ns),.87))
        proof.append((pts[0],pts[-1],rise,length))
    return v,f,uv,mat,proof

def make(name,v,f,uv,materials,indices=None):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f);me.update()
    for m in materials:
        me.materials.append(m)
    layer=me.uv_layers.new(name="Felt UV")
    for poly,coords in zip(me.polygons,uv):
        poly.use_smooth=len(poly.vertices)==4 or len(poly.vertices)==3
        if indices is not None:
            poly.material_index=indices[poly.index]
        for li,point in zip(poly.loop_indices,coords):
            layer.data[li].uv=point
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def mat(name,color,rough):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["IOR"].default_value=1.47
    p.inputs["Sheen Weight"].default_value=.27
    p.inputs["Sheen Roughness"].default_value=.71
    p.inputs["Specular IOR Level"].default_value=.28
    return m,p

def wool_material(out):
    m,p=mat("Warm oat compressed wool felt",(.71,.647,.528),.87)
    nn=2048
    rng=np.random.default_rng(184305)
    u=np.arange(nn,dtype=np.float32)[None,:]/nn
    v=np.arange(nn,dtype=np.float32)[:,None]/nn
    warp=.023*np.sin(2*pi*(3*u+2*v))+.006*np.sin(2*pi*(7*v-3*u))
    macro=.018*np.sin(2*pi*(u*4.+v*6.+8*warp))+.012*np.cos(2*pi*(u*7.-v*8.-11*warp))
    # Model hundreds of thousands of crossed, short fibre-bundle footprints
    # in the color/roughness/normal atlas. Fine visible silhouettes use mesh.
    d=np.zeros((nn,nn),dtype=np.float32)
    n=240000
    cx=rng.uniform(0,nn,n);cy=rng.uniform(0,nn,n)
    a=rng.uniform(0,2*pi,n)
    shape=rng.uniform(2.,9.6,n)
    bend=rng.uniform(.25,2.3,n)
    strength=rng.uniform(-.44,.71,n)
    for t in np.linspace(-.5,.5,10):
        yy=np.remainder(np.rint(cy+shape*np.sin(a)*t+bend*np.sin(t*pi)*np.cos(a)).astype(np.int32),nn)
        xx=np.remainder(np.rint(cx+shape*np.cos(a)*t-bend*np.sin(t*pi)*np.sin(a)).astype(np.int32),nn)
        np.add.at(d,(yy,xx),strength*(.9-abs(t)))
    mm=(d*2+np.roll(d,1,0)+np.roll(d,-1,0)+np.roll(d,1,1)+np.roll(d,-1,1))/6.
    mm=np.tanh(mm*.55).astype(np.float32)
    tint=np.array([.71,.649,.537],dtype=np.float32)
    col=np.clip(tint[None,None,:]+(macro+.092*mm)[:,:,None]*np.array([1.,.93,.74],dtype=np.float32),0,1)
    rough=np.clip(.84+.06*mm-.33*macro,.77,.95)
    gy=(np.roll(mm,1,0)-np.roll(mm,-1,0))*.78
    gx=(np.roll(mm,1,1)-np.roll(mm,-1,1))*.78
    nnm=np.stack((gx,gy,np.ones_like(gx)),axis=-1)
    nnm=nnm/np.linalg.norm(nnm,axis=2,keepdims=True)*.5+.5
    tdir=out/"textures";tdir.mkdir()
    tex=[
        image_from_values("H305 oat fiber | Color",col,tdir/"H305_color.png","sRGB"),
        image_from_values("H305 oat fiber | Roughness",rough,tdir/"H305_roughness.png","Non-Color"),
        image_from_values("H305 oat fiber | Tangent normal",nnm,tdir/"H305_normal.png","Non-Color")]
    nt=m.node_tree
    for i,t in enumerate(tex):
        nd=nt.nodes.new("ShaderNodeTexImage");nd.image=t
        if i<2:
            nt.links.new(nd.outputs["Color"],p.inputs[("Base Color","Roughness")[i]])
        else:
            nm=nt.nodes.new("ShaderNodeNormalMap");nm.inputs["Strength"].default_value=.77
            nt.links.new(nd.outputs["Color"],nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"],p.inputs["Normal"])
    return m

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    v,f,uv,z=core_mesh()
    core=make("H305 solid matted wool body",v,f,uv,[wool_material(out)])
    vf,ff,uf,ix,proof=fiber_mesh(z)
    wool_tints=[(.766,.715,.617),(.691,.641,.551),(.618,.571,.478)]
    strands=make("H305 actual rooted curl fibers",vf,ff,uf,
                 [mat(f"Felt surface wool shade {i+1}",col,.86-.015*i)[0] for i,col in enumerate(wool_tints)],ix)
    strands["fiber_count"]=len(proof)
    core["reference"]="Friendsheep hand-felted undyed wool ca. 76 mm; Glencroft felted wool about 70 mm. Original warm undyed appearance."
    core["material_note"]="Dryer ball, compressed solid wool, not a detergent dispenser; geometry does not test appliance operation or performance."
    origin_proof={"fiber_count":len(proof),"probes":[[list(x),list(y),float(a),float(b)] for x,y,a,b in proof[::95]]}
    (out/"fiber-specimens.json").write_text(json.dumps(origin_proof,indent=2)+"\n",encoding="utf8")
    core.select_set(True);strands.select_set(True);bpy.context.view_layer.objects.active=core
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_image_format="AUTO",export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H305 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=="MESH"]
    if len(obs)!=2: raise ValueError("expected solid felt plus actual modeled fibers")
    return sc,next(o for o in obs if "matted wool" in o.name),next(o for o in obs if "curl fibers" in o.name)

def glb_texture_setup(out):
    path=out/(ID+".glb")
    with path.open("rb") as fp:
        magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
        if (magic,ver,kind)!=(b"glTF",2,0x4E4F534A) or total!=path.stat().st_size:
            raise ValueError("bad GLB")
        doc=json.loads(fp.read(n))
    m=next(m for m in doc["materials"] if "compressed wool" in m["name"])
    pbr=m["pbrMetallicRoughness"]
    images=doc.get("images",[])
    if (len(images)<3 or any("bufferView" not in x for x in images) or
        not {"baseColorTexture","metallicRoughnessTexture"}<=pbr.keys() or "normalTexture" not in m):
        raise ValueError("portable felt PBR maps incomplete")
    return len(images)

def audit(out,fmt):
    sc,core,hair=load(out,fmt)
    bpy.context.view_layer.update()
    info=json.loads((out/"fiber-specimens.json").read_text(encoding="utf8"))
    parts={}
    for ob in (core,hair):
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1e-15 for f in bm.faces):
            raise ValueError(f"open or degenerate fiber/core geometry {ob.name}")
        if bm.calc_volume(signed=True)<=0 or not ob.data.uv_layers.active:
            raise ValueError("wrong orientation or missing UVs")
        parts[ob.name]=dict(verts=len(bm.verts),faces=len(bm.faces),volume_mm3=round(bm.calc_volume()*1e9,4))
        if ob==hair and len(bm.verts)!=info["fiber_count"]*40:
            raise ValueError("tubular fibers lost or fused during import")
        bm.free()
    vp=[core.matrix_world @ v.co for v in core.data.vertices]
    lo,hi=np.min(vp,axis=0),np.max(vp,axis=0)
    widths=(hi-lo)*1000
    if min(widths)<70. or max(widths)>76. or abs(lo[2])>2e-5:
        raise ValueError(f"bad real dryer ball dimensions or origin {widths}, {lo}")
    bvh=BVHTree.FromPolygons(vp,[tuple(p.vertices) for p in core.data.polygons])
    hp=np.array([tuple(hair.matrix_world@v.co) for v in hair.data.vertices])
    if np.min(hp[:,2])<-.00018:
        raise ValueError("wool fibers below the expected ground")
    # Sample roots against the reopened/reimported skin and prove the strand
    # endpoints themselves still exist in the actual hair mesh.
    gap=[]
    for root,tip,drape,length in info["probes"]:
        q,n,_,dist=bvh.find_nearest(root)
        signed=(Vector(root)-q).dot(n)
        if signed>-.000045 or signed<-.00034 or np.min(np.sum((hp-np.asarray(root))**2,axis=1))>.00005**2:
            raise ValueError("a representative embedded root misses the actual solid felt/fiber shell")
        if np.min(np.sum((hp-np.asarray(tip))**2,axis=1))>.00005**2:
            raise ValueError("fiber endpoint missing after format transfer")
        gap.append(signed)
    images=glb_texture_setup(out) if fmt=="glb" else len({
        nd.image.name for nd in core.data.materials[0].node_tree.nodes
        if nd.type=="TEX_IMAGE" and nd.image and nd.image.packed_file and tuple(nd.image.size)==(2048,2048)})
    if images<3: raise ValueError("packed fiber atlas maps missing")
    return dict(format=fmt,parts=parts,diameter_mm=widths.round(3).tolist(),actual_fibers=info["fiber_count"],
                sample_roots=len(gap),embedded_depth_mm=[round(-max(gap)*1000,4),round(-min(gap)*1000,4)],
                embedded_PBR_maps=images,texture="2048² base, roughness, tangent normal")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists(): raise FileExistsError(dest)
    sc,core,hair=load(out,fmt)
    if view=="pair":
        for o in (core,hair):
            o.location.x=-.041
            copy=o.copy();sc.collection.objects.link(copy)
            copy.location.x=.040
            copy.location.y=.031
            copy.rotation_euler.z=1.52
    cam=studio(sc)
    for l in [o for o in sc.objects if o.type=="LIGHT"]:
        l.location*=.25
        l.data.size*=.29
        l.data.size_y*=.29
        l.data.energy*=.071
        orient(l,(0,0,.040))
    warm=sc.world.node_tree.nodes["Background"]
    warm.inputs["Color"].default_value=(.34,.325,.294,1.)
    warm.inputs["Strength"].default_value=.44
    opts=dict(hero=((.163,-.184,.130),(0,0,.0358),.104),
              detail=((.123,-.146,.100),(.008,-.022,.057),.038),
              pair=((.153,-.205,.183),(0,.015,.034),.189))
    loc,focus,scale=opts[view]
    cam.location=loc;orient(cam,focus)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.81)
    sc.cycles.samples=spp
    sc.cycles.adaptive_threshold=.0035
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","detail","pair"),default="hero")
    ap.add_argument("--size",type=int,default=1280)
    ap.add_argument("--samples",type=int,default=64)
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",args.revision):
        raise ValueError("expected exclusive revision rNN")
    project=args.project.resolve()
    if not (project/"DOT_TASK.md").is_file() or not (project/"assets"/"Studio").is_dir():
        raise ValueError("pass the actual house-building project")
    out=project/"assets"/"Studio"/ID/args.revision
    if args.action=="build":build(out)
    elif args.action=="audit":print(json.dumps(audit(out,args.format),indent=2))
    else:
        if not 320<=args.size<=4096 or not 1<=args.samples<=256:
            raise ValueError("invalid dimensions or samples")
        render(out,args.format,args.view,args.size,args.samples)

if __name__=="__main__":
    main()
