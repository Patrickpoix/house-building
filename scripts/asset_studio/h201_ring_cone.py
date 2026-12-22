"""H201 / Alder cove: an original turned ash ring cone, not a ring model.
Blender 5.2.3: -b --factory-startup --python-exit-code 1 -P this.py --
  build --project PATH
  audit blend|glb --project PATH
  render blend|glb hero|detail --project PATH [--size 1920] [--samples 64]
Working files, PNGs and QA go only under assets/Studio/H201/<revision>.
Dimensions in mm in source; Blender and GLB scene dimensions are in metres.
"""
import argparse
import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET = "H201"
BODY = "H201 Ash cone"
FOOT = "H201 Recessed leather foot"
SLICES = 192
N = 2048
MM = .001
REFERENCES = [
    "https://www.laval-europe.com/en/jewellery-display-stands/wooden-base/jempinis-base/cone-shaped-wooden-ring-holder-56265.html",
    "https://www.westpack.com/eur_eu_eng/ring-cone-04961020830.html",
    "https://www.mygift.com/products/set-of-6-natural-wood-cone-ring-holders",
]

# Groove is a soft cove below the main contact band, not drawn into the texture.
# A very small top land has continuous rounded shoulders for easy loading.
BODY_BEZ = (
    ((1.,1.20),(4.,1.20),(11.90,1.20),(12.24,1.20),8),
    ((12.24,1.20),(12.53,1.20),(12.65,1.02),(12.69,.79),7),
    ((12.69,.79),(12.72,.57),(12.83,.50),(13.18,.50),6),
    ((13.18,.50),(13.82,.50),(14.51,.55),(14.78,.96),8),
    ((14.78,.96),(15.14,1.51),(15.10,2.11),(14.94,2.55),8),
    ((14.94,2.55),(14.75,3.06),(14.43,3.31),(14.48,3.83),9),
    ((14.48,3.83),(14.52,4.16),(14.46,4.46),(14.40,4.76),9),
    ((14.40,4.76),(12.27,15.41),(7.22,37.33),(2.19,51.40),120),
    ((2.19,51.40),(1.98,51.99),(1.80,52.60),(1.00,52.60),14),
)
FOOT_BEZ = (
    ((1.,0.),(4.,0.),(11.85,0.),(12.02,0.),7),
    ((12.02,0.),(12.21,0.),(12.32,.05),(12.35,.23),7),
    ((12.35,.23),(12.39,.45),(12.37,.81),(12.30,1.02),7),
    ((12.30,1.02),(12.24,1.18),(12.13,1.20),(11.96,1.20),7),
    ((11.96,1.20),(10.,1.20),(4.,1.20),(1.,1.20),7),
)


def sample(segs):
    out = [segs[0][0]]
    for k, (a, b, c, d, steps) in enumerate(segs):
        if k and segs[k-1][3] != a:
            raise ValueError("Open profile")
        t = (np.arange(1, steps+1)/steps)[:, None]
        p = 1-t
        out.extend((p**3*np.array(a) + 3*p*p*t*np.array(b)
                    + 3*p*t*t*np.array(c) + t**3*np.array(d)).tolist())
    return np.array(out, dtype=np.float64)


def create_mesh(name, geometry, mat, wood=False):
    n = SLICES
    angles = np.arange(n)*math.tau/n
    c, s = np.cos(angles), np.sin(angles)
    rs, zs = geometry.T
    verts = [(r*x*MM,r*y*MM,z*MM)
             for r,z in geometry for x,y in zip(c,s)]
    bottom = len(verts)
    verts += [(0,0,zs[0]*MM),(0,0,zs[-1]*MM)]
    faces, uvs = [], []
    start = int(np.argmax(rs))
    if wood:
        # Three atlas islands: cylindrical side (arc length), top and underside planar.
        arc = np.r_[0., np.linalg.norm(np.diff(geometry, axis=0),axis=1).cumsum()]
        vc = .43+.54*(arc-arc[start])/(arc[-1]-arc[start])
    def flat(i,j,top):
        ox = .75 if top else .25
        rho = rs[i]
        if not wood:
            return .5+rho*c[j]/27., .5+rho*s[j]/27.
        return ox+rho*c[j]/70., .218+(1 if top else -1)*rho*s[j]/90.
    for i in range(len(rs)-1):
        for j in range(n):
            l=(j+1)%n
            faces.append((i*n+j,i*n+l,(i+1)*n+l,(i+1)*n+j))
            if wood and i >= start and (i < len(rs)-10):
                u0=.025+.95*j/n
                u1=.025+.95*(j+1)/n
                uvs.append(((u0,vc[i]),(u1,vc[i]),(u1,vc[i+1]),(u0,vc[i+1])))
            else:
                top=i >= len(rs)-10
                uv4=tuple(flat(k,m,top) for k,m in ((i,j),(i,l),(i+1,l),(i+1,j)))
                uvs.append(uv4)
    for j in range(n):
        l=(j+1)%n
        faces.append((bottom,l,j))
        uvs.append((((.25 if wood else .5),.218 if wood else .5),
                    flat(0,l,False),flat(0,j,False)))
        k=len(rs)-1
        faces.append((bottom+1,k*n+j,k*n+l))
        uvs.append((((.75 if wood else .5),.218 if wood else .5),
                    flat(k,j,True),flat(k,l,True)))
    mesh=bpy.data.meshes.new(name+" mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    if mesh.validate(verbose=True):
        raise ValueError("Mesh required repair")
    uv_layer=mesh.uv_layers.new(name="Millimetre finish")
    uv_data=np.array([v for uv in uvs for v in uv],dtype=np.float32).ravel()
    uv_layer.data.foreach_set("uv",uv_data)
    mesh.materials.append(mat)
    for f in mesh.polygons:
        f.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def png(out,name,payload,linear):
    dst=out/"textures"/(name+".png")
    if dst.exists():
        raise FileExistsError(dst)
    image=bpy.data.images.new(name,width=N,height=N,alpha=True)
    image.colorspace_settings.name="Non-Color" if linear else "sRGB"
    pixels=np.ones((N,N,4),np.float32)
    pixels[:,:,:3]=payload if payload.ndim==3 else payload[:,:,None]
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw=str(dst)
    image.file_format="PNG"
    image.save()
    image.pack()
    image.filepath="//textures/"+dst.name
    return image


def pbr(out,name,rgb,rough,height,scale_x,scale_y):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*tuple(float(x) for x in np.median(rgb[::32,::32,:],axis=(0,1))),1)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value=0.
    shader.inputs["IOR"].default_value=1.47
    dy,dx=np.gradient(height,float(scale_y)/N,float(scale_x)/N)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    for i,(slot,payload,linear) in enumerate((
        ("Base Color",rgb,False),("Roughness",rough,True),("Normal",.5+.5*normal,True),
    )):
        sampler=tree.nodes.new("ShaderNodeTexImage")
        sampler.location=(-560,250-260*i)
        sampler.image=png(out,name+"_"+slot.replace(" ",""),np.clip(payload,0,1),linear)
        port=sampler.outputs["Color"]
        if slot=="Normal":
            tangent=tree.nodes.new("ShaderNodeNormalMap")
            tangent.location=(-220,-250)
            tree.links.new(port,tangent.inputs["Color"])
            port=tangent.outputs["Normal"]
        tree.links.new(port,shader.inputs[slot])
    return mat


def ash(out,profile):
    # All islands evaluate the same continuous virtual ash billet, not unrelated grain decals.
    q=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=np.broadcast_arrays(q[None,:],q[:,None])
    idx=int(np.argmax(profile[:,0]))
    outer=profile[idx:]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(outer,axis=0),axis=1))]
    z=np.interp((v-.43)/.54*arc[-1],arc,outer[:,1]).astype(np.float32)
    r=np.interp((v-.43)/.54*arc[-1],arc,outer[:,0]).astype(np.float32)
    a=math.tau*(u-.025)/.95
    x=r*np.cos(a);y=r*np.sin(a)
    is_side=v>.40
    x=np.where(is_side,x,70*(u-np.where(u>.5,.75,.25)))
    y=np.where(is_side,y,90*(v-.218)*np.where(u>.5,1,-1))
    z=np.where(is_side,z,np.where(u>.5,52.58,.75))
    # Offset growth centre and grain direction; shallow ring-porous earlywood.
    yy=.87*y-8.7+.044*z
    xx=x+17.8-.031*z+.12*np.sin(z*.24+y*.23)
    grain=np.hypot(xx,yy)
    spring=np.exp(-(((grain*.52+.17*np.sin(.26*grain+.069*z))%1-.20)/.105)**2)
    rays=np.sin(14*np.arctan2(yy,xx)+.017*z)**18
    wav=np.sin(15.9*x+9.1*y+.116*z+.34*np.sin(.51*y+.081*z))
    cells=np.sin(9.16*x-11.44*y+.59*z+.39*np.sin(z*.24+x))
    pore=spring*np.maximum(0,wav)**10*np.maximum(0,.59+.38*cells)
    base=1+.033*np.sin(grain*1.32)+.033*np.sin(.29*x+.37*y+.024*z)-.085*spring-.111*pore+.014*rays
    rgb=base[...,None]*np.array((.776,.634,.468),dtype=np.float32)
    rough=.441+.092*pore+.045*spring-.028*rays+.011*wav
    height=.0083*spring-.018*pore+.0038*cells+.0029*wav
    return pbr(out,"Natural oiled ash",rgb,rough,height,89.,95.)


def leather(out):
    q=(np.arange(N,dtype=np.float32)+.5)/N
    x=27*q[None,:];y=27*q[:,None]
    crease=np.sin(x*19.9+1.6*np.sin(y*13.3))
    specks=np.maximum(0,np.sin(x*31.+y*21.3+.73*np.sin(y*46.)))**9
    cloud=np.cos(x*1.15+y*1.99+.55*np.sin(y*4.15))
    factor=1.+.04*cloud-.063*specks+.021*crease
    rgb=factor[...,None]*np.array((.50,.343,.246),dtype=np.float32)
    height=.0081*crease+.0090*cloud-.011*specks
    return pbr(out,"Cognac vegetable-tanned leather",rgb,.666+.067*specks+.018*crease,height,27.,27.)


def new_json(path,value):
    with path.open("x",encoding="utf8") as f:
        json.dump(value,f,ensure_ascii=False,indent=2)
        f.write("\n")


def build(out):
    family=out.parent
    family.mkdir(parents=True,exist_ok=True)
    marker=family/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:
            f.write("*\n")
    if marker.read_text(encoding="utf8").strip()!="*":
        raise ValueError("Refusing to save binaries under a non-private asset folder")
    out.mkdir(exist_ok=False)
    (out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    profile=sample(BODY_BEZ)
    wood=create_mesh(BODY,profile,ash(out,profile),True)
    create_mesh(FOOT,sample(FOOT_BEZ),leather(out))
    wood["category"]="Turned ring cone (display, not measurement)"
    wood["reference_urls"]="\n".join(REFERENCES)
    wood["design_note"]="Alder cove; oiled ash with mechanically separate recessed leather disk"
    wood["overall_mm"]=[round(float(2*np.max(profile[:,0])),3),round(float(2*np.max(profile[:,0])),3),52.60]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("BUILD END",out,flush=True)


def glb_meta(path):
    with path.open("rb") as f:
        magic,ver,total,size,kind=struct.unpack("<4sIIII",f.read(20))
        if (magic,ver,total,kind)!=(b"glTF",2,path.stat().st_size,0x4e4f534a):
            raise ValueError("Bad GLB container")
        d=json.loads(f.read(size))
    mats=d["materials"]
    images=d["images"]
    needed={t["source"] for t in d["textures"]}
    assert len(mats)==2 and len(images)>=6 and len(needed)>=6
    assert all("bufferView" in images[i] and "uri" not in images[i] for i in needed)
    assert all("uri" not in b for b in d["buffers"])
    for m in mats:
        p=m["pbrMetallicRoughness"]
        assert m.get("normalTexture") and p.get("baseColorTexture") and p.get("metallicRoughnessTexture")
    return len(needed)


def open_file(out, mode):
    path=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        imgs=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(imgs)==6 and all(i.packed_file and tuple(i.size)==(N,N) for i in imgs)
        tex=len(imgs)
    else:
        tex=glb_meta(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    return bpy.context.scene,tex


def world_geom(obj, glb):
    geom=bmesh.new()
    try:
        geom.from_mesh(obj.data)
        geom.transform(obj.matrix_world)
        raw=sum(not e.is_manifold for e in geom.edges)
        if glb and raw:
            bmesh.ops.remove_doubles(geom,verts=list(geom.verts),dist=1e-8)
        bad=sum(not e.is_manifold for e in geom.edges)
        deg=sum(f.calc_area()<=1e-14 for f in geom.faces)
        vol=geom.calc_volume(signed=True)
        pos=np.array([tuple(v.co) for v in geom.verts])
        lo=pos.min(0)*1000
        hi=pos.max(0)*1000
        assert not bad and not deg and vol>0 and obj.data.uv_layers
        assert len(obj.data.materials)==1 and obj.data.materials[0].use_nodes
        bvh=BVHTree.FromBMesh(geom)
        return bvh,dict(name=obj.name,verts=len(pos),raw_open=raw,non_manifold=bad,
                        zero_faces=deg,volume_mm3=vol*1e9,lo_mm=lo.tolist(),hi_mm=hi.tolist())
    finally:
        geom.free()


def radius_at(bvh,z,theta):
    c,s=math.cos(theta),math.sin(theta)
    v,_,_,_=bvh.ray_cast(Vector((.027*c,.027*s,z*MM)),Vector((-c,-s,0)),.028)
    if v is None:
        raise ValueError("No cone wall at "+str((z,theta)))
    return math.hypot(v.x,v.y)*1000


def witness(bvh,bore,width):
    # Rounded inside rim; witnesses are sampled in memory only, never included in the .blend, .glb, or PNG.
    lip=.31
    t=np.linspace(-width/2,width/2,17)
    d=np.maximum(0,np.abs(t)-(width/2-lip))
    inner=bore/2+lip-np.sqrt(np.maximum(0,lip*lip-d*d))
    angles=np.arange(48)*math.tau/48+math.pi/(2*SLICES)
    def clearance(center):
        return np.array([[rr-radius_at(bvh,center+offset,a) for a in angles]
                         for rr,offset in zip(inner,t)])
    lo,hi=8.,46.
    assert np.min(clearance(lo))<0 and np.min(clearance(hi))>0
    for _ in range(18):
        m=(lo+hi)*.5
        if np.min(clearance(m))>=0: hi=m
        else: lo=m
    at=clearance(hi)
    support=np.min(at,axis=0)
    lift_min=float(np.min(clearance(hi+.5)))
    drop_min=float(np.min(clearance(hi-.5)))
    assert float(np.min(at))>=-1e-5 and float(np.max(support))<.018
    assert lift_min>.090 and drop_min<-.090
    return dict(inner_diameter_mm=bore,width_mm=width,centre_z_mm=hi,
                angles=len(angles),axial_sections=len(t),max_contact_clearance_mm=float(np.max(support)),
                lift_half_mm_min_clearance_mm=lift_min,lower_half_mm_interference_mm=-drop_min)


def audit(out,mode):
    scene,tex=open_file(out,mode)
    objs=list(scene.objects)
    assert {o.name for o in objs}=={BODY,FOOT} and all(o.type=="MESH" for o in objs)
    body, body_info=world_geom(bpy.data.objects[BODY],mode=="glb")
    foot, foot_info=world_geom(bpy.data.objects[FOOT],mode=="glb")
    sz_body=np.array(body_info["hi_mm"])-body_info["lo_mm"]
    assert np.allclose(sz_body,(30.00,30.00,52.10),atol=.25)
    assert abs(foot_info["lo_mm"][2])<.00003
    assert abs(body_info["lo_mm"][2]-.5)<.001
    contact=[]
    for r in (0.,3.4,7.2,10.8,11.80):
        for a in ([0.] if r == 0. else np.arange(12)*math.tau/12):
            probe=Vector((r*math.cos(a)*MM,r*math.sin(a)*MM,0.00048))
            top,_,_,_=foot.ray_cast(probe,Vector((0,0,1)),.002)
            wood,_,_,_=body.ray_cast(probe,Vector((0,0,1)),.002)
            assert top and wood and abs(top.z-.00120)<1e-6 and abs(wood.z-top.z)<1e-6
            contact.append(1000*float(wood.z-top.z))
    fit=[witness(body,d,w) for d,w in ((15.7,2.1),(18.2,3.4),(21.0,4.6))]
    assert fit[0]["centre_z_mm"]>fit[1]["centre_z_mm"]>fit[2]["centre_z_mm"]
    result=dict(format=mode,version=bpy.app.version_string,embedded_texture_count=tex,
                geometry=[body_info,foot_info],foot_attachment_contact_points=len(contact),
                max_abs_foot_attachment_gap_mm=max(abs(c) for c in contact),virtual_witness=fit,
                limits="Horizontal rigid circular bands only; not a guarantee for every real setting or ring.")
    receipt=out/("audit-"+mode+".json")
    if receipt.exists():
        print("Existing receipt retained; results freshly recomputed.",flush=True)
    else:
        new_json(receipt,result)
    print("H201 AUDIT PASS",json.dumps(result),flush=True)


def point(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    scene,_=open_file(out,mode)
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():
        raise FileExistsError(dest)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.00008))
    floor=bpy.data.materials.new("Temporary warm alabaster paper")
    floor.diffuse_color=(.565,.491,.418,1)
    floor.use_nodes=True
    bs=floor.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=floor.diffuse_color
    bs.inputs["Roughness"].default_value=.89
    bpy.context.object.data.materials.append(floor)
    for label,loc,power,sz,sy,c in (
        ("Warm panorama key",(-.118,-.144,.168),3.9,.168,.10,(1,.94,.855)),
        ("Broad edge bounce",(.142,.119,.114),2.8,.157,.113,(.91,.95,1)),
        ("Camera side fill",(.127,-.100,.072),.85,.084,.095,(1,.985,.938)),
    ):
        area=bpy.data.lights.new(label,"AREA")
        area.shape="RECTANGLE";area.size=sz;area.size_y=sy;area.energy=power;area.color=c
        o=bpy.data.objects.new(label,area);scene.collection.objects.link(o)
        o.location=loc;point(o,(0.,0.,.026))
    world=bpy.data.worlds.new("Temporary daylight fill")
    scene.world=world;world.use_nodes=True
    bg=world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.58,.56,.53,1)
    bg.inputs["Strength"].default_value=.24
    camd=bpy.data.cameras.new("Temporary studio lens")
    camera=bpy.data.objects.new("Temporary studio camera",camd)
    scene.collection.objects.link(camera);scene.camera=camera
    camd.type="ORTHO";camd.clip_start=.0004;camd.clip_end=5
    if view=="hero":
        camera.location=(.083,-.122,.090);point(camera,(0,0,.025));camd.ortho_scale=.076
    else:
        camera.location=(.052,-.095,.027);point(camera,(0,-.003,.0095));camd.ortho_scale=.039
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=(dev.type=="OPTIX" and "RTX" in dev.name)
    assert any(d.use for d in prefs.devices),"RTX OptiX not available"
    scene.cycles.device="GPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.adaptive_threshold=.009
    scene.render.resolution_x=size;scene.render.resolution_y=size*3//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    scene.render.filepath=str(dest)
    print("Render",mode,view,flush=True)
    bpy.ops.render.render(write_still=True)
    print("H201 RENDER DONE",dest,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("what",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--revision",choices=("r01",),default="r01")
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert (a.project/"DOT_TASK.md").is_file() and (a.project/"assets").is_dir()
    out=a.project.resolve()/"assets"/"Studio"/ASSET/a.revision
    if a.what=="build":
        assert not a.mode and not a.view
        build(out)
    elif a.what=="audit":
        assert a.mode and not a.view
        audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)


if __name__=="__main__":
    main()
