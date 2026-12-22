"""H110 - "Amber spindle", a dedicated wooden honey dipper.

Photo/scaled references: https://www.redecker.de/honigheber-753513
(130 mm beech one-piece with relief grooves) and
https://www.lecreuset.com/honey-pot-meringue/ST00259000716001.html
(their notched pot and contrasting silicone ribbed tool). The original
piece is a 151.43 mm whole maple turning with six measured real rounded
annular channels, not a spoon, pestle or existing straight roller.
No material scans, photos, honey, cookware or branding are exported.

Blender -- build r01; -- audit r01 blend|glb;
-- render r01 blend|glb hero|detail [--size 1600] [--samples 64].
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H110"
N=144
F=[
    (-24.6,0.32), (-24.4,2), (-24,3.7), (-23.45,5.85),
    (-22.6,8.76), (-21.4,10.35), (-19.5,11.65), (-16,12.7),
    (-12,13.45), (-8,13.9), (-3,14.14), (2,14),
    (7,13.67), (12,12.84), (16,11.65), (19,10.35),
    (21.4,8.8), (23.7,6), (25.2,4.6), (27,3.85),
    (31,3.56), (42,3.4), (61,3.6), (82,4.75),
    (94,5), (107,4.65), (114,4.16), (118,4.04),
    (121,4.3), (123,4.46), (124,4.35), (125,4.05),
    (125.8,3.4), (126.35,2.48), (126.71,1.37), (126.83,0.32),

]
G=[
    (-17.6,3.38,3.36), (-11.1,3.46,3.8), (-4.6,3.55,4.22), (1.9,3.55,4.18),
    (8.4,3.42,3.83), (14.9,3.32,3.34),
]
CENTRE=(F[0][0]+F[-1][0])*.5
D=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(F,F[1:])]
M=[D[0]]+[0. if x*y<=0 else 2/(1/x+1/y) for x,y in zip(D,D[1:])]+[D[-1]]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)









def ease(v):
    u=max(0.,min(1.,v))
    return u*u*(3-2*u)


def radial(x):
    j=next((j for j,v in enumerate(F[1:]) if x<=v[0]+1e-9),len(F)-2)
    a,b=F[j:j+2]
    L=b[0]-a[0]
    u=(x-a[0])/L
    rad=(2*u**3-3*u*u+1)*a[1]+(u**3-2*u*u+u)*L*M[j]+(-2*u**3+3*u*u)*b[1]+(u**3-u*u)*L*M[j+1]
    for c,w,d in G:
        rad-=d*(1-ease((abs(x-c)-.39)/(w*.5-.39)))
    return rad


def design():
    xs=sorted(set(round(x,6) for x in [a[0] for a in F]+
                  [F[0][0]+(F[-1][0]-F[0][0])*i/640 for i in range(641)]+
                  [c+i*step for c,w,d in G for step in (w/8,) for i in range(-4,5)]))
    sampled=[xs[0]]
    for x in xs[1:-1]:
        if x-sampled[-1]>.012 and xs[-1]-x>.012:
            sampled.append(x)
    sampled.append(xs[-1])
    data=[(x,radial(x)) for x in sampled]
    H=[v for v in data if v[0]<24]
    T=[v for v in data if v[0]>100]
    lo,hi=-.2,.06
    for _ in range(55):
        m=(lo+hi)*.5
        if max(r-m*x for x,r in H)-max(r-m*x for x,r in T)>0:
            hi=m
        else:
            lo=m
    m=(hi+lo)*.5
    top=max((r-m*x,x) for x,r in H)
    grip=max((r-m*x,x) for x,r in T)
    return data,m,max(top[0],grip[0]),top[1],grip[1]


PROFILE,SLOPE,OFFSET,HEAD_FLOOR,HANDLE_FLOOR=design()


def wood(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    t=math.tau
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:]-.5,p[:,None]-.5
    wave=.22*np.sin(t*(2*x+3*y))+.09*np.sin(t*(5*x-8*y))
    knots=.17*np.sin(t*(3*x-7*y))+.06*np.cos(t*(13*x+28*y))
    fibres=.42*np.sin(t*(x*1.26+y*71.+knots))+.31*np.cos(t*(x*.19+y*156.+wave))
    band=np.sin(t*(x*.41+y*21.+wave))*.5+.5
    trees=.53*np.cos(t*(.8*x+9*y)+knots)+.37*np.sin(t*(2.1*x+5*y))
    sill=(.5+.5*np.sin(t*(x*2+y*182.+knots)))**13
    side=(
        np.array((.676,.455,.267),dtype=np.float32)
        *(1+(.107*band+.073*trees+.047*fibres-.10*sill)[...,None])
    )
    rough=.402+.035*band+.025*fibres+.04*sill
    depth=.014*(.28*band+.31*fibres-.15*sill+.23*trees)
    A=material(out,"H110 longitudinal waxed maple",side,rough,depth,180.)
    rad=np.hypot(x+.071,1.28*(y-.039))
    rings=np.sin(t*(38.*rad+.16*np.cos(t*y*3)+.05*np.sin(t*x*17))) *.5+.5
    pores=(.5+.5*np.sin(t*(x*147+y*111)+15*rad))**10
    end=(1+(.081*rings-.13*rings**8-.04*pores)[...,None])*np.array((.664,.431,.246),dtype=np.float32)
    B=material(out,"H110 exposed transverse endgrain",end,.44+.042*rings,.011*(.3*rings-.26*pores),31.)
    for mat in (A,B):
        sh=mat.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.09
        sh.inputs["Coat Roughness"].default_value=.36
    return A,B


def spindle(mats):
    zz=[]
    for x,r in PROFILE:
        zz.append([( .001*(x-CENTRE), .001*r*math.cos(t), .001*(OFFSET+SLOPE*x+r*math.sin(t)))
                   for t in (k*math.tau/N for k in range(N))])
    V=[p for r in zz for p in r]
    FACES=[]
    CHARTS=[]
    IDS=[]
    for j in range(len(zz)-1):
        x,r=PROFILE[j]
        x2,r2=PROFILE[j+1]
        for i in range(N):
            k=(i+1)%N
            FACES.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
            CHARTS.append((((x-F[0][0])/160,i/N),((x-F[0][0])/160,(i+1)/N),
                           ((x2-F[0][0])/160,(i+1)/N),((x2-F[0][0])/160,i/N)))
            IDS.append(0)
    for j in (0,len(zz)-1):
        x,r=PROFILE[j]
        order=list(range(N))
        if j==0:
            order.reverse()
        FACES.append(tuple(j*N+i for i in order))
        CHARTS.append(tuple((.5+.5*math.cos(i*math.tau/N)*r/2.4,
                             .5+.5*math.sin(i*math.tau/N)*r/2.4) for i in order))
        IDS.append(1)
    me=bpy.data.meshes.new("Amber maple turned continuous timber")
    me.from_pydata(V,[],FACES)
    check(not me.validate(),"Invalid maple profile surfaces")
    me.update()
    for m in mats:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Long side & exposed endgrain chart")
    for p,row,mat in zip(me.polygons,CHARTS,IDS):
        p.material_index=mat
        p.use_smooth=p.index<len(FACES)-2
        for i,xy in zip(p.loop_indices,row):
            uv.data[i].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new("H110 - Amber Spindle maple dipper",me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use the original Blender project, not the text-only copy")
    return root/"assets"/"Studio"/ASSET/rev




def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    flag=out.parent/".gitignore"
    if not flag.exists():
        write_new(flag,"*\n")
    check(flag.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    ob=spindle(wood(root,out))
    ob["Use"]="Maple honey dipper with six individually profiled rounded channels"
    ob["References"]="Redecker Honigheber 753513; Le Creuset Signature Honey Pot"
    ob["Datum"]="Centre of supported X span; +Z up; resting pose over ground plane"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H110 saved; audit native and GLB, then render",flush=True)


def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),"Six internal 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==2 and len(doc["images"])>=5 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded figured wood maps")
        for m in doc["materials"]:
            check("normalTexture" in m and all(k in m["pbrMetallicRoughness"] for k in
                  ("baseColorTexture","metallicRoughnessTexture")),"Actual glTF wood texture slots")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==1 and sc.objects[0].type=="MESH","Only one solid tool in the delivered asset")
    return sc


def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        unmerged=sum(not e.is_manifold for e in bm.edges)
        if unmerged:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.0e-8)
        bm.normal_update()
        coords=[v.co for v in bm.verts]
        volume=bm.calc_volume(signed=True)
        chk=dict(nonmanifold=sum(not e.is_manifold for e in bm.edges),
                 zero_faces=sum(f.calc_area()<2e-13 for f in bm.faces),
                 volume_m3=volume, faces=len(bm.faces), positions=len(coords), seam_edges_before=unmerged,
                 lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                 hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        check(not chk["nonmanifold"] and not chk["zero_faces"] and volume>0 and bool(ob.data.uv_layers),"Closed, positive UV mesh")
        return BVHTree.FromBMesh(bm),chk
    finally:
        bm.free()


def shot(tree,x,y,z,direction):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,z*.001)),Vector(direction),.2)
    check(d is not None,f"Missing surface at {x},{y},{z} direction {direction}")
    return d*1000





def params(x):
    for a,b in zip(W,W[1:]):
        if x<=b[0]:
            f=(x-a[0])/(b[0]-a[0])
            return tuple((1-f)*u+f*v for u,v in zip(a[1:],b[1:]))
    return W[-1][1:]





def fit(sc):
    bvh,mesh=surface(sc.objects[0])
    dims=[round(v-u,3) for u,v in zip(mesh["lo_mm"],mesh["hi_mm"])]
    check(151.35<dims[0]<151.5 and 28.12<dims[1]<28.4 and 28.<dims[2]<30,
          "Honey dipper dimensions")
    hf=-3+shot(bvh,HEAD_FLOOR-CENTRE,0,-3,(0,0,1))
    tf=-3+shot(bvh,HANDLE_FLOOR-CENTRE,0,-3,(0,0,1))
    check(max(abs(hf),abs(tf),abs(mesh["lo_mm"][2]))<.018,"No actual two-end level support")
    angles=[(math.cos(i*math.tau/32),math.sin(i*math.tau/32)) for i in range(32)]
    def rad_at(x, pair):
        a,b=pair
        return shot(bvh,x-CENTRE,0,OFFSET+SLOPE*x,(0,a,b))
    groups=[]
    for x,w,d in G:
        k=w*.5
        left=[rad_at(x-k,a) for a in angles]
        low=[rad_at(x,a) for a in angles]
        right=[rad_at(x+k,a) for a in angles]
        depth=[min(a,b)-c for a,b,c in zip(left,right,low)]
        check(min(depth)>2.55 and min(low)>7.45,"Circular groove must have real depth and a thick core")
        widths=[]
        # A conservative external annular recess relative to the local
        # neighbouring shoulders, and an openly accessible radial width.
        v=0.
        for i in range(49):
            off=(2*i/48-1)*k
            r=rad_at(x+off,(1.,0.))
            lim=max(min(left),min(right)) if not -k<off<k else .5*(1-off/k)*left[0]+.5*(1+off/k)*right[0]
            if r<lim-1.2:
                widths.append(off)
            v+=math.pi*max(0,lim*lim-r*r)*w/48.
        groom=max(widths)-min(widths)
        check(1.65<groom<3.2,"Groove too narrow or open profile not defined")
        groups.append(dict(head_axis_position_mm=x,minimum_groove_depth_mm=round(min(depth),3),
                           minimum_root_diameter_mm=round(2*min(low),3),open_band_at_1p2_mm=groom,
                           sampled_groove_negative_volume_mm3=round(v,3)))
    # The centre of the grip serves pickup; the deliberately lowered
    # far tip is the second table bearing, not part of finger clearance.
    pickup_span=range(38,83)
    span_transition=range(28,120)
    pick=[-3+shot(bvh,x-CENTRE,0,-3,(0,0,1)) for x in pickup_span]
    transition=[-3+shot(bvh,x-CENTRE,0,-3,(0,0,1)) for x in span_transition]
    check(min(pick)>2.9 and max(pick)>7.5,"Mid-handle pickup clearance above tabletop")
    check(min(transition)>.60,"Unexpected contact along the transition to the deliberate tip bearing")
    return dict(dimensions_mm=dims,mesh=mesh,head_ground_gap_mm=round(hf,5),grip_end_ground_gap_mm=round(tf,5),
                lateral_head_ring_rays=len(G)*32*3,checked_flutes=groups,
                grip_pickup_span_from_head_end_mm=[round(pickup_span.start-F[0][0],2),round(pickup_span.stop-1-F[0][0],2)],
                grip_pickup_minmax_clearance_mm=[round(min(pick),3),round(max(pick),3)],
                full_handle_transition_min_clearance_mm=round(min(transition),3),
                limitations="Actual enclosed solid and exterior recesses; not a viscous flow, honey capture or material-food certification.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    data={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h110-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H110 QA",json.dumps(data),flush=True)
    return sc,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m







def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.096,.120,.130),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.185,-.161,.198),8.5,.29,.139,(1,.94,.84)),
        ((.12,.15,.15),5.7,.18,.106,(.88,.937,1)),
        ((.145,-.13,.12),1.15,.15,.11,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((-.016,0,.016))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0.,0,.014),(.08,-.172,.109),.177),
        "detail": ((-.054,0,.013),(-.05,-.135,.064),.080),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.001
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h110-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H110 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()
