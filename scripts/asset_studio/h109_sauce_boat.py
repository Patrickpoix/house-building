"""H109 - "Briar" open tabletop sauce boat, an independent serveware category.

Official manufacturer photos and scale:
https://www.lecreuset.com/heritage-gravy-boat-white/71226146010005.html
  16 fl oz stoneware, approx. 251 x 94 x 96 mm; open mouth, handle and pour lip.
https://www.crateandbarrel.com/aspen-porcelain-gravy-boat-with-saucer/s347275
  20 fl oz, about 216 x 89 mm horizontal dimensions; low elongated
  filled body and separate grip (this original does not include a saucer).
No copied CAD, imagery or trade dress. The boat is a low sauce server with
an exposed tapering pouring lip and an offset lateral handle, not a lidded
teapot, a tall drinking-water pitcher, or a general bowl. No heat claims.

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

ASSET="H109"
N=264
P=[
    (2,1.4,-2,2.15,0), (24,11,-2.3,2.14,0), (38,20,-2.6,2.1,0),
    (42.5,23.5,-2.65,1.83,0), (43.5,24.5,-2.65,1.35,0), (44.1,24.9,-2.5,0.62,0),
    (44.8,25.5,-2.4,0.12,0), (45.4,26,-2.35,0,0), (47.66,27.15,-2.32,0,0),
    (48.31,27.68,-2.31,0.15,0), (48.72,28.1,-2.26,0.48,0), (49.05,28.46,-2.21,1.25,0),
    (49.53,28.78,-2.15,2.22,0), (51.09,29.29,-2.04,3.44,0), (54.24,30.6,-1.98,5.31,0.055),
    (58.45,32.8,-1.4,8.23,0.09), (62.08,34.71,-0.8,12.18,0.13), (65.33,36.3,-0.38,17.04,0.19),
    (67.86,37.88,0.08,22.17,0.25), (69.55,39.21,0.6,28.91,0.32), (70.61,40.1,1.06,35.55,0.41),
    (71.34,40.81,1.18,42.87,0.49), (72.54,41.49,1.26,50.86,0.58), (73.74,42.43,1.24,58.96,0.71),
    (75.86,43.08,1.09,66.33,0.87), (78.28,43.68,0.66,72.82,0.99), (79.65,44.02,0.29,75.1,1),
    (79.94,44.04,0.16,76.35,1), (79.71,43.78,0.11,77.3,1), (79.19,43.26,0.12,77.96,1),
    (78.33,42.49,0.15,78.23,1), (77.55,41.71,0.2,78.18,1), (76.8,40.97,0.24,77.78,1),
    (76.18,40.33,0.29,77.02,1), (75.56,39.83,0.36,75.89,1), (74.63,39.22,0.58,73.92,0.98),
    (72.92,38.65,0.81,70.06,0.9), (70.59,37.97,1.02,64.34,0.77), (68.49,37.05,1.05,57.04,0.63),
    (67.25,36.22,0.8,49.57,0.51), (66.25,35.56,0.67,41.89,0.44), (65.72,34.88,0.87,34.55,0.35),
    (64.52,33.83,0.68,27.91,0.28), (62.8,32.58,0.31,22.19,0.22), (60.37,31.02,-0.24,17.09,0.17),
    (57.16,29.31,-0.98,12.88,0.11), (53.22,27.13,-1.43,10.26,0.065), (49.4,25.57,-1.7,9.08,0.027),
    (43.3,22.15,-1.83,8.66,0.012), (33.58,17.21,-2.19,8.47,0), (17.04,8.52,-2.45,8.45,0),
    (2,1.5,-2.57,8.45,0),
]
# X, Z, lateral radius, in-plane radius of the separate fused clay loop.
ARCH=[
    (72.2,59,5.9,3.7), (77.8,59,6.7,4.15), (85.6,60,7.15,4.9),
    (94.2,63,7.35,5.42), (102.4,64.2,7.5,5.85), (109.6,62.6,7.6,5.95),
    (115,57.8,7.62,6), (118,51.4,7.59,6), (117.7,43.8,7.55,5.96),
    (114.9,36.6,7.53,5.82), (109,30.7,7.31,5.48), (101.4,26.4,7.07,5.17),
    (93.4,24.5,6.79,4.71), (83.8,24.05,6.6,4.21), (74,24,6.2,3.68),
    (66.05,24,5.7,3.2),
]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)








def hull(row,t):
    a,b,c,z,g=row
    C,S=math.cos(t),math.sin(t)
    reach=math.atan2(S,-C)
    return (c+a*C-14.65*g*math.exp(-((reach/.32)**2)),b*S*(1+.14*C+.026*math.sin(2*t)),
            z+g*(-4.8*math.exp(-((reach/.20)**2))+1.22*C+.12*math.sin(3*t)))


def lathe(name,rings,mats,zones=None):
    n=len(rings[0])
    V=[tuple(i*.001 for i in p) for r in rings for p in r]
    faces=[]
    charts=[]
    mat=[]
    dist=[0.]
    circum=[]
    for j,r in enumerate(rings):
        if j:
            dist.append(dist[-1]+math.dist(r[0],rings[j-1][0]))
        s=[0.]
        for i in range(n):
            s.append(s[-1]+math.dist(r[i],r[(i+1)%n]))
        circum.append(s)
    for j in range(len(rings)-1):
        lo=j*n
        hi=lo+n
        for i in range(n):
            k=(i+1)%n
            faces.append((lo+i,lo+k,hi+k,hi+i))
            charts.append(((circum[j][i]/341,dist[j]/341),(circum[j][i+1]/341,dist[j]/341),
                       (circum[j+1][i+1]/341,dist[j+1]/341),(circum[j+1][i]/341,dist[j+1]/341)))
            mat.append(zones(j) if zones else 0)
    for j in (0,len(rings)-1):
        order=list(range(n))
        if j==0:
            order.reverse()
        faces.append(tuple(j*n+i for i in order))
        charts.append(tuple((.5+rings[j][i][0]/341,.5+rings[j][i][1]/341) for i in order))
        mat.append(zones(j) if zones else 0)
    me=bpy.data.meshes.new(name)
    me.from_pydata(V,[],faces)
    check(not me.validate(),"Invalid rotational surface")
    me.update()
    for m in mats:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Turned pottery mm")
    for i,(f,q) in enumerate(zip(me.polygons,charts)):
        f.use_smooth=i<len(faces)-2
        f.material_index=mat[i]
        for l,xy in zip(f.loop_indices,q):
            uv.data[l].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob



def body(mats):
    rings=[[hull(row,t*math.tau/N) for t in range(N)] for row in P]
    return lathe("H109 01 Body - lowered pouring lip and foot",rings,mats,lambda j:int(j>=29))


def ctr(i,u):
    q1=ARCH[i]
    q2=ARCH[i+1]
    q0=ARCH[i-1] if i else tuple(2*a-b for a,b in zip(q1,q2))
    q3=ARCH[i+2] if i+2<len(ARCH) else tuple(2*b-a for a,b in zip(q1,q2))
    return tuple(.5*(2*b+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)
                 for a,b,c,d in zip(q0,q1,q2,q3))


def handle(mat):
    points=[ctr(j,i/9) for j in range(len(ARCH)-1) for i in range(9)]+[ARCH[-1]]
    rings=[]
    for i,(x,z,ry,rz) in enumerate(points):
        a=points[max(0,i-1)]
        b=points[min(i+1,len(points)-1)]
        dx,dz=b[0]-a[0],b[1]-a[1]
        h=math.hypot(dx,dz)
        rings.append([(x-rz*math.sin(t)*dz/h, ry*math.cos(t),z+rz*math.sin(t)*dx/h)
                      for t in (math.tau*j/56 for j in range(56))])
    return lathe("H109 02 Handle - separate joined clay loop",rings,[mat])


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None]
    t=math.tau
    broader=.49*np.cos(t*(5*x+8*y))+.34*np.sin(t*(7*x-13*y))
    glaze=.44*np.cos(t*(15*x+47*y)+.4*broader)+.29*np.sin(t*(29*x-36*y)-broader)
    clay=.53*np.cos(t*(162*x+212*y))+.27*np.sin(t*(225*x-166*y))
    freckle=(np.maximum(np.random.default_rng(109531).random((RESOLUTION,RESOLUTION),dtype=np.float32)
                        -.9959,0.)*201)**1.5
    mats=[]
    for name,c,r,d in (
        ("H109 persimmon mineral terracotta glaze",(.648,.350,.234),.421,.018),
        ("H109 cream pouring well glaze",(.838,.707,.534),.329,.013)):
        rgb=(1+(.037*broader+.025*glaze+.011*clay-.135*freckle)[...,None])*np.array(c,dtype=np.float32)
        rough=r+.034*glaze+.017*clay+.14*freckle
        relief=d*(.16*broader+.28*glaze+.12*clay-.17*freckle)
        m=material(out,name,rgb,rough,relief,340.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.145 if r<.4 else .094
        sh.inputs["Coat Roughness"].default_value=.34 if r<.4 else .40
        mats.append(m)
    return mats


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
    mats=finishes(root,out)
    ob=body(mats)
    ob["Use"]="Open tabletop sauce boat, forward lip on -X, upright axis +Z"
    ob["Material"]="Persimmon satin terracotta and a cream glazed interior"
    ob["References"]="Le Creuset Heritage Gravy Boat and Crate and Barrel Aspen Gravy Boat"
    loop=handle(mats[0])
    loop["Use"]="Separate editable slip-joined ceramic grip with two measured sockets"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H109 built; fit calculations and actual views remain",flush=True)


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
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Both colourways embed their PBR maps")
        for m in doc["materials"]:
            check("normalTexture" in m and all(k in m["pbrMetallicRoughness"] for k in
                  ("baseColorTexture","metallicRoughnessTexture")),"Actual glTF textures")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==2 and all(o.type=="MESH" for o in sc.objects),
          "Only sauce boat and separate handle, no display objects")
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
    body_obj=next(o for o in sc.objects if o.name.startswith("H109 01"))
    loop_obj=next(o for o in sc.objects if o.name.startswith("H109 02"))
    h,body_dims=surface(body_obj)
    l,loop_dims=surface(loop_obj)
    parts=(body_dims,loop_dims)
    dims=[round(max(p["hi_mm"][i] for p in parts)-min(p["lo_mm"][i] for p in parts),3) for i in range(3)]
    check(214<dims[0]<223 and 86<dims[1]<91 and 79<dims[2]<81,"Vessel dimensions")
    angles=[(math.cos(i*math.tau/72),math.sin(i*math.tau/72)) for i in range(72)]
    feet=[]
    for i in range(32):
        x,y,z=hull((46.4,26.55,-2.33,0,0),math.tau*i/32)
        feet.append(-3+shot(h,x,y,-3,(0,0,1)))
    check(max(map(abs,feet))<.035,"Base-ring contact at ground")
    floor=90-shot(h,-2.4,0,90,(0,0,-1))
    check(8.37<floor<8.57,"Sauce bowl empty centre floor")
    vol=0.
    for i in range(52):
        z=12.50+i
        pol=[shot(h,0,0,z,(a,b,0)) for a,b in angles]
        vol+=sum(r*pol[(j+1)%len(pol)]*math.sin(math.tau/72)*.5 for j,r in enumerate(pol))
    check(340000<vol<417000,"Defined reduced-range basin volume implausible")
    lip=[]
    for j in range(72):
        t=j*math.tau/72
        # March narrowly across actual top rim at each meridian, not
        # an ideal ray placed directly on a rounded tessellation vertex.
        rows=[]
        for i in (28,29,30,31,32):
            x,y,_=hull(P[i],t)
            rows.append((90-shot(h,x,y,90,(0,0,-1)),x,y))
        lip.append(max(rows,key=lambda q:q[0]))
    ztip=lip[36][0]
    flank=min(lip[32][0],lip[40][0])
    angle=.24
    rolled=[z*math.cos(angle)+x*math.sin(angle) for z,x,y in lip]
    idx=min(range(len(rolled)),key=lambda j:rolled[j])
    check(71.95<ztip<72.65 and flank-ztip>3.7 and 35<=idx<=37,
          "The lowered open lip must be the primary exit when tipped towards -X")
    totals=[]
    for zone,z0 in (("top",59.),("bottom",24.)):
        clear=[]
        weld=[]
        for dz in (-1.6,0,1.6):
            for y in (-1.8,0,1.8):
                z=z0+dz
                inner=shot(h,0,y,z,(1,0,0))
                outer=145-shot(h,145,y,z,(-1,0,0))
                root=shot(l,0,y,z,(1,0,0))
                clear.append(root-inner)
                weld.append(outer-root)
        check(min(clear)>1.0 and min(weld)>1.3,f"Handle contact and cavity clearance: {zone}")
        totals.append(dict(zone=zone,socket_samples=len(weld),min_overlap_mm=round(min(weld),4),
                           tip_min_cavity_clearance_mm=round(min(clear),4)))
    apertures=[]
    for z in (40,42,44,46,48,50):
        for y in (-3,0,3):
            hull_outer=145-shot(h,145,y,z,(-1,0,0))
            loop_inner=shot(l,0,y,z,(1,0,0))
            apertures.append(loop_inner-hull_outer)
    check(min(apertures)>34,"Opposed body and grip leave insufficient measured reach-through space")
    return dict(dimensions_mm=dims,mesh_reports=parts,foot_points=len(feet),
                ground_contact_max_mm=round(max(map(abs,feet)),5),interior_floor_mm=round(floor,3),
                interior_volume_sampled_between_12_and_64_mm_ml=round(vol/1000,3),volume_radial_rays=52*72,
                lip_samples=len(lip)*5,spout_height_mm=round(ztip,3),lip_flank_above_tip_mm=round(flank-ztip,3),
                first_exit_index_at_13p75_degrees=idx,handle_connections=totals,
                clear_grip_span_min_mm=round(min(apertures),3),grip_gap_points=len(apertures),
                limited_to="Geometric volume, deformed-angle reference and grip. Not a pour simulation, temperature, food-contact or impact claim.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    data={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h109-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H109 QA",json.dumps(data),flush=True)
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
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.109,.142,.136),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.31,-.25,.34),19.2,.39,.21,(1,.94,.84)),
        ((.22,.23,.23),10.7,.25,.17,(.88,.937,1)),
        ((.24,-.16,.16),2.7,.21,.16,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((.01,0,.038))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.013,0,.039),(.11,-.31,.166),.286),
        "detail": ((.012,-.004,.044),(-.11,-.273,.295),.269),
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
    with tempfile.TemporaryDirectory(prefix=".h109-render-",dir=out) as tmpdir:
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
    print("H109 PNG SAVED",dest,flush=True)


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
