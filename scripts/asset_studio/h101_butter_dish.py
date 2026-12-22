"""H101 – original two-piece warm stoneware covered butter dish.

Sources (observed manufacturer's photographs, no borrowed meshes/textures):
https://www.emilehenry.com/en/116-2449-butter-dish.html
https://www.emilehenry.com/21080-large_default/butter-dish.jpg
https://www.emilehenry.com/21081-large_default/butter-dish.jpg
https://www.emilehenry.com/img/p/1/1/6/scenario.jpg
https://www.lecreuset.com/signature-butter-dish-white/70841000010131.html
The ceramic profile, lift knob, material and dimensions are original.
Usage after Blender's --: build r01 [--root PATH]; audit r01 blend|glb;
render r01 blend|glb hero|detail|open [--device OPTIX|CPU] [--size 1600] [--samples 64].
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

ASSET = "H101"
BASE = "01 Stoneware base"
COVER = "02 Glazed cover"
K = 25
# Each profile line gives half length, half width, corner radius and Z in mm.
# The base begins under the recessed foot, ascends to the bearing ledge and
# goes over the smoothly raised locating bead, then ends in the serving well.
TRAY = [
    (3,3,2.8,1.65),(53,28,8.8,1.65),(67.6,34,9,1.52),
    (69.3,35.7,9,1.19),(70,36.4,9.1,.42),(70.45,36.85,9.25,.08),
    (71,37.4,9.4,0),(73.4,39.8,9.7,0),(73.95,40.35,9.8,.08),
    (74.4,40.8,9.9,.33),(74.8,41.2,10,.95),(76.2,42.2,10.3,2.31),
    (80,44.9,11,3.30),(84.1,47.7,12.4,4.26),(86.9,49.7,13.7,5.35),
    (88,50.5,14.2,6.82),(88.15,50.65,14.3,7.85),(87.95,50.45,14.3,8.9),
    (87.3,49.8,14.1,9.66),(86.36,48.86,13.8,9.96),
    (85.2,47.7,13.5,10),(79,42,12.7,10),
    (77.7,40.6,12.4,10.01),(75.17,38.17,12,10.28),
    (74.77,37.77,11.8,10.89),(74.40,37.40,11.6,11.8),
    (74.00,37.00,11.4,12.69),(73.42,36.42,11.1,13.05),
    (72.62,35.62,10.8,13.07),(71.67,34.67,10.7,12.65),
    (71.02,34.02,10.45,11.79),(70.47,33.47,10.15,10.57),
    (69.59,32.59,10,9.79),(68.40,31.40,9.8,9.42),
    (66.6,30.8,9.2,9.3),(52,23,8.5,9.3),(3,3,2.8,9.3),
]
# Continuous, open-bottom cover: start at its inner crown, run down the
# inside and around the rounded opening, up the outer shoulder, through the
# integral undercut knob's neck and finish across its soft cap.
LID = [
    (3,3,2.8,48.9),(24,17,10.6,48.87),(49.5,26.3,11.9,48.32),
    (62.4,29.75,13,46.2),(67.2,31.6,13.85,43.15),
    (70.52,33.7,14.1,38),(72.88,35.53,14,31.9),(74.33,37.06,13.85,25),
    (75.11,38.17,13.5,18.6),(75.56,39.2,13.24,13.25),
    (75.76,39.62,13.2,11.01),(76.02,39.88,13.2,10.36),
    (76.48,40.34,13.3,10.09),(77.12,40.98,13.4,10),
    (78.58,42.44,13.75,10),(79.45,43.31,14,10),
    (80.25,44.11,14.1,10),(81.08,44.94,14.23,10),
    (81.73,45.59,14.34,10.14),(82.09,45.95,14.4,10.57),
    (82.2,46.06,14.48,11.28),(82.07,45.93,14.56,13.4),
    (81.68,45.15,14.7,18.3),(80.88,44.06,14.95,25.4),
    (79.57,42.51,15.06,32.55),(77.15,40.42,15.22,39.3),
    (73.9,38.03,15.2,44.3),(70.33,35.75,15.0,47.75),
    (65.2,33.36,14.5,50.26),(59.5,30.2,13.8,51.55),
    (48.4,25.7,12.9,52.4),(38.5,20.8,12.45,52.72),
    (26.3,15.6,11.9,52.8),(15.5,11.55,9.8,52.81),
    (12,9.0,7.9,53.08),(10.06,7.62,6.9,53.57),
    (9.37,7.04,6.55,54.16),(8.96,6.72,6.3,55.2),
    (8.87,6.62,6.2,56.4),(9.13,6.81,6.34,57.73),
    (10.32,7.44,6.91,58.64),(12.56,8.58,7.9,59.28),
    (15.25,9.79,8.92,59.82),(17.98,11.13,10.2,60.51),
    (19.45,12.06,10.95,61.64),(19.94,12.42,11.3,63.03),
    (19.65,12.21,11.1,64.42),(18.47,11.5,10.65,65.55),
    (16.3,10.52,9.7,66.37),(13.2,8.82,8.22,67.02),(3,3,2.8,67.45),
]


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def ring(row):
    a, b, r, z = row
    return [
        (cx + r*math.cos(math.tau*(q+j/(K-1))*.25),
         cy + r*math.sin(math.tau*(q+j/(K-1))*.25), z)
        for q,(cx,cy) in enumerate(((a-r,b-r),(-a+r,b-r),
                                    (-a+r,-b+r),(a-r,-b+r)))
        for j in range(K)
    ]


def ceramic(name, profile, mats, bare_edges=()):
    rings = [ring(row) for row in profile]
    n = len(rings[0])
    verts = [tuple(v*.001 for v in p) for rr in rings for p in rr]
    distances = [0.]
    for a,b in zip(profile, profile[1:]):
        distances.append(distances[-1]+math.dist((a[0],a[1],a[3]),(b[0],b[1],b[3]))*.75)
    spans = []
    for rr in rings:
        arc = [0.]
        for i in range(n):
            arc.append(arc[-1]+math.dist(rr[i],rr[(i+1)%n]))
        spans.append(arc)
    planes = []
    charts = []
    for j in range(len(rings)-1):
        for i in range(n):
            k = (i+1)%n
            planes.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
            charts.append(((spans[j][i]/395,distances[j]/395),
                           (spans[j][i+1]/395,distances[j]/395),
                           (spans[j+1][i+1]/395,distances[j+1]/395),
                           (spans[j+1][i]/395,distances[j+1]/395)))
    for j in (0,len(rings)-1):
        points = list(range(n))
        if j == 0:
            points.reverse()
        planes.append(tuple(j*n+i for i in points))
        charts.append(tuple((.5+rings[j][i][0]/395,.5+rings[j][i][1]/395) for i in points))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], planes)
    require(not mesh.validate(), f"{name}: invalid input mesh")
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name="Ceramic unwrapped millimetre bands")
    for idx,(face,tex) in enumerate(zip(mesh.polygons,charts)):
        face.use_smooth = idx < (len(rings)-1)*n
        if face.use_smooth and idx//n in bare_edges:
            face.material_index = 1
        for li,xy in zip(face.loop_indices,tex):
            uv.data[li].uv = xy
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def finish(root, out):
    import numpy as np
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    q = (np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y = q[None,:],q[:,None]
    tau = math.tau
    drift = .55*np.sin(tau*(3*x+5*y))+.31*np.cos(tau*(13*x-4*y))
    cloud = .44*np.sin(tau*(21*x+17*y)+drift)+.28*np.cos(tau*(39*x-11*y)+.5*drift)
    stipple = np.random.default_rng(130711).random((RESOLUTION,RESOLUTION),dtype=np.float32)
    fleck = (np.maximum(0,stipple-.993)*126.)**1.7
    fine = .47*np.sin(tau*(245*x-137*y))+.36*np.cos(tau*(189*x+277*y))
    pigment = (drift*.028+cloud*.027+fine*.008-fleck*.15)
    colors = (
        ("Matte oatmeal brown glazing",(.624,.481,.358),.48,.025),
        ("Bare clay on turned bearing foot",(.661,.534,.414),.72,.047),
        ("Warm ivory mineral satin glaze",(.887,.792,.646),.33,.012),
    )
    mats = []
    for name,rgb,rough,relief in colors:
        base = (1+pigment[...,None])*np.array(rgb,dtype=np.float32)
        roughness = rough-.022*drift+.018*cloud+.015*fine+.14*fleck
        height = (.22*drift+.27*cloud+.18*fine-.14*fleck)*relief
        m = material(out,name,base,roughness,height,395.)
        if rough < .6:
            shader = m.node_tree.nodes["Principled BSDF"]
            shader.inputs["Coat Weight"].default_value = .13 if rough < .4 else .075
            shader.inputs["Coat Roughness"].default_value = .31 if rough < .4 else .46
        mats.append(m)
    return mats


def outdir(root, rev):
    require(re.fullmatch(r"r[0-9]{2,}",rev), "Revision must be rNN")
    require((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
            "Use the original project root, not the text-only clone")
    return root/"assets"/"Studio"/ASSET/rev


def lock_write(path, text):
    with path.open("x",encoding="utf8",newline="\n") as f:
        f.write(text)


def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    family = out.parent
    family.mkdir(parents=True,exist_ok=True)
    lock = family/".gitignore"
    if not lock.exists():
        lock_write(lock,"*\n")
    require(lock.read_text(encoding="utf8").strip()=="*", "Asset binary exclusion could not be verified")
    out.mkdir(exist_ok=False)
    base, clay, glaze = finish(root,out)
    tray = ceramic(BASE,TRAY,[base,clay],range(3,10))
    lid = ceramic(COVER,LID,[glaze])
    tray["Function"] = "Ground-centred serving base with turned bearing foot and raised cover locator"
    lid["Function"] = "Detachable hollow cover; flared knob is a continuous part of the ceramic shell"
    tray["Finish"] = "Oat brown satin and kiln-fired unglazed bearing surface"
    lid["Finish"] = "Warm ivory pooled satin mineral glaze, continuous editable mesh"
    tray["Units"] = "m, +Z up"
    lid["Units"] = "m, +Z up"
    require(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),
                                      compress=True,relative_remap=False)=={"FINISHED"},"BLEND save")
    require(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                                      export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export")
    print("H101 BUILD SAVED -- reopen/import audits still required",flush=True)


def load(out,mode):
    source = out/(ASSET+"."+mode)
    require(source.is_file() and source.stat().st_size>10000, f"Missing or incomplete {source}")
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        images = {n.image for m in bpy.data.materials if m.use_nodes
                  for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image is not None}
        require(len(images)>=9 and all(im.packed_file and tuple(im.size)==(2048,2048) for im in images),
                "Native materials must contain nine packed 2K maps")
    else:
        with source.open("rb") as f:
            magic, version, size, length, typ = struct.unpack("<4s4I",f.read(20))
            require((magic,version,size,typ)==(b"glTF",2,source.stat().st_size,0x4e4f534a),"GLB header")
            doc = json.loads(f.read(length))
        require(len(doc["images"])>=7 and all("bufferView" in i and "uri" not in i for i in doc["images"]),
                "PBR image buffers embedded")
        require(len(doc["materials"])==3 and all("normalTexture" in m and
                "metallicRoughnessTexture" in m["pbrMetallicRoughness"] and
                "baseColorTexture" in m["pbrMetallicRoughness"] for m in doc["materials"]),"GLB PBR slots")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=True)
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type=="MESH"]
    require(len(meshes)==len(scene.objects)==2,"Deliverable must contain two editable meshes only")
    return scene, next(o for o in meshes if o.name.startswith("01 ")), next(o for o in meshes if o.name.startswith("02 "))


def bvh_qa(ob):
    bm = bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw = sum(not e.is_manifold for e in bm.edges)
        # GLB may split exactly coincident map seams. Weld for audit only.
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.0e-8)
        bm.normal_update()
        volume = bm.calc_volume(signed=True)
        bad = sum(not e.is_manifold for e in bm.edges)
        zeros = sum(f.calc_area()<1.e-12 for f in bm.faces)
        require(volume>0 and not bad and not zeros and bool(ob.data.uv_layers),
                f"Mesh invalid: {ob.name}; solid={volume}, nonmanifold={bad}, degenerate={zeros}")
        coords = [v.co for v in bm.verts]
        b = dict(mesh=ob.name,faces=len(bm.faces),vertices=len(coords),seam_edges_before=raw,nonmanifold=bad,
                 zero_faces=zeros,volume_m3=volume, minimum_mm=[round(min(p[i] for p in coords)*1000,3) for i in range(3)],
                 maximum_mm=[round(max(p[i] for p in coords)*1000,3) for i in range(3)])
        return BVHTree.FromBMesh(bm), b
    finally:
        bm.free()


def ray(tree, origin, direction, limit=1000):
    hit,normal,tri,distance = tree.ray_cast(Vector(tuple(x*.001 for x in origin)),Vector(direction),limit*.001)
    require(hit is not None, f"Expected geometry not found from {origin} / {direction}")
    return [v*1000 for v in hit], distance*1000


def validate(tree_t, tree_c, base_b, lid_b):
    require(abs(base_b["minimum_mm"][2]) < .01 and 67 < lid_b["maximum_mm"][2] < 68,
            "Base ground origin, closed lid height")
    seat_xy = [(s*81.1,t) for s in (-1,1) for t in (-20,0,20)]
    seat_xy += [(t,s*43.8) for s in (-1,1) for t in (-60,-30,0,30,60)]
    seat = []
    for x,y in seat_xy:
        base_top = ray(tree_t,(x,y,75),(0,0,-1))[0][2]
        lid_btm = ray(tree_c,(x,y,2),(0,0,1))[0][2]
        seat.append(lid_btm-base_top)
    require(max(abs(d) for d in seat)<.14,"Actual rim fails to meet base bearing ledge")
    locator = []
    for z in (10.7,11.3,12.4,12.95):
        for i in range(72):
            t = math.tau*i/72
            x,y = math.cos(t),math.sin(t)
            _,lid_dist=ray(tree_c,(0,0,z),(x,y,0.))
            _,inward=ray(tree_t,(140*x,140*y,z),(-x,-y,0.))
            locator.append(lid_dist-(140-inward))
    require(.35<min(locator) and max(locator)<5.25,"Cover locator must be clear inside lip all around")
    foot = [ray(tree_t,(x,y,-1),(0,0,1))[0][2]
            for x,y in ((72.2,0),(-72.2,0),(0,38.6),(0,-38.6))]
    require(max(abs(z) for z in foot)<.03,"Four ground probes must meet the trimmed foot ring")
    probe = []
    for x in (-60,-40,-20,0,20,40,60):
        for y in (-29,-15,0,15,29):
            top=ray(tree_c,(x,y,14),(0,0,1))[0][2]
            bot=ray(tree_t,(x,y,20),(0,0,-1))[0][2]
            probe.append(top-bot)
    require(min(probe)>34,"Insufficient closed height over sample butter envelope 120 x 58 mm")
    neck = ray(tree_c,(0,0,55.8),(0,1,0))[1]
    knob = ray(tree_c,(0,0,62.6),(0,1,0))[1]
    require(knob-neck>5.1,"Pinch-grip overhang insufficient")
    return dict(seat_positions=len(seat),seat_abs_max_mm=round(max(abs(x) for x in seat),4),
                foot_ground_probes=len(foot),locator_rays=len(locator),locator_gap_mm=[round(min(locator),3),round(max(locator),3)],
                cavity_vertical_probes=len(probe),cavity_clearance_min_mm=round(min(probe),3),
                knob_overhang_mm=round(knob-neck,3), nominal_butter_envelope_mm=[120,58,32])


def audit(out, mode, write=True):
    scene, tray, lid = load(out, mode)
    ta,tb = bvh_qa(tray)
    la,lb = bvh_qa(lid)
    fit = validate(ta,la,tb,lb)
    receipt = {"asset":ASSET,"verified_format":mode,"models":[tb,lb],"actual_mesh_fit":fit,
               "checks_limit":"Fit samples only; no visual, manufacturing, temperature or food-safety claim."}
    if write:
        lock_write(out/("h101-fit-"+mode+".json"), json.dumps(receipt,indent=2)+"\n")
    print("H101 QA",json.dumps(receipt),flush=True)
    return scene,tray,lid


def render(out,mode,view,device,size,samples):
    destiny=out/f"{mode}-{view}-{size}.png"
    require(not destiny.exists(),f"Refusing to overwrite {destiny}")
    scene,tray,lid=audit(out,mode,write=False)
    if view=="open":
        lid.location.x += .125
        lid.location.y += .116
        lid.location.z -= .01
        lid.rotation_euler.z -= math.radians(15)
        scene.view_layers[0].update()
    stage=bpy.data.materials.new("Temporary warm limestone studio")
    stage.use_nodes=True
    bs=stage.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(.383,.327,.260,1)
    bs.inputs["Roughness"].default_value=.91
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00010))
    bpy.context.object.data.materials.append(stage)
    world=bpy.data.worlds.new("Temporary product studio ambient")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.34,.38,.42,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.32
    scene.world=world
    target = Vector((.053,.055,.023) if view=="open" else (0.,0.,.026))
    for offset,watts,sx,sy,rgb in (
        ((-.33,-.27,.43),26.,.36,.24,(1,.94,.86)),
        ((.17,.25,.33),18.,.31,.22,(.87,.937,1)),
        ((.24,-.11,.19),4.,.20,.19,(1,.97,.93))):
        bpy.ops.object.light_add(type="AREA", location=target+Vector(offset))
        key=bpy.context.object
        key.data.shape="RECTANGLE"
        key.data.energy=watts
        key.data.size=sx
        key.data.size_y=sy
        key.data.color=rgb
        key.rotation_euler=(target-key.location).to_track_quat("-Z","Y").to_euler()
    shot={
        "hero": ((.29,-.37,.238),.256,(0,0,.030)),
        "detail": ((.21,-.37,.145),.132,(.003,-.012,.042)),
        "open": ((.42,-.29,.57),.365,(.053,.055,.023)),
    }
    offset,scale,aim=shot[view]
    pos=Vector(aim)
    bpy.ops.object.camera_add(location=pos+Vector(offset))
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.003
    camera.rotation_euler=(pos-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if device=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use=dev.type=="OPTIX" and "RTX" in dev.name
        require(any(dev.use for dev in prefs.devices),"No OptiX RTX render device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.012
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    # Render first without writing the final file. Publish with a Windows
    # non-overwriting rename after verifying PNG footer and closing the file.
    with tempfile.TemporaryDirectory(prefix=".h101-render-",dir=out) as scratch:
        tmp=Path(scratch)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            require(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Render did not produce completed PNG")
        require(not destiny.exists(),f"Refusing to overwrite {destiny}")
        if sys.platform=="win32":
            tmp.rename(destiny)
        else:
            import os
            os.link(tmp,destiny)
    print("H101 PNG SAVED",destiny,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=outdir(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()
