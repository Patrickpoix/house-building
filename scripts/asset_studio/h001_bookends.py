"""H001 / Caldera bookends; Blender 5.2.3, meters, no external packages/assets.

Structure studies (not visual copies):
  Muuto Compile: https://www.muuto.com/product/Compile-Bookend--CLEBND/CLEBND03/
  BENT Heavy Duty: https://www.bent.design/products/metal-bookend
Muuto documents cut-and-bent powder-coated sheet; BENT gives a 140 mm cube
and under-book base. Original narrower body, squarer shoulder, short toe
and replaceable cork backing. No load rating or real-world test implied.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile
import zlib

import bmesh
import bpy
from mathutils import Vector
import numpy as np

ID = "H001"
REFS = (
    "https://www.muuto.com/product/Compile-Bookend--CLEBND/CLEBND03/",
    "https://www.bent.design/products/metal-bookend",
)
T = 2.6
CORK_Z = 1.8
MID_Z = CORK_Z + T / 2
R = 5.5                 # shell midline: inside 4.2 / outside 6.8 mm
W = 61.
D = 118.
DZ = 157.
ROWS = 20
SIDES = {"Left": (-.122, -math.pi / 2), "Right": (.122, math.pi / 2)}
OUTER = "Powder-coated steel • warm mineral"
PAD = "Pressed natural cork • unsealed"

def m(v):
    return tuple(x / 1000 for x in v)

def args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["build", "audit", "render"])
    ap.add_argument("revision", type=str)
    ap.add_argument("--project-root", type=Path, required=True)
    ap.add_argument("--format", choices=["blend", "glb"], default="blend")
    ap.add_argument("--view", choices=["hero", "detail", "back"], default="hero")
    ap.add_argument("--device", choices=["OPTIX", "CPU"], default="OPTIX")
    ap.add_argument("--size", type=int, default=1560)
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}", a.revision):
        ap.error("revision must be rNN or rNNN")
    if not 320 <= a.size <= 3000 or not 4 <= a.samples <= 256:
        ap.error("size 320–3000, samples 4–256")
    a.project_root = a.project_root.resolve(strict=True)
    if not (a.project_root / "DOT_TASK.md").is_file() or not (a.project_root / "assets").is_dir():
        ap.error("expected the actual house-building checkout, not the text clone")
    a.asset_root = a.project_root / "assets" / "Studio" / ID
    if a.asset_root.resolve().parent != a.project_root / "assets" / "Studio":
        ap.error("asset root must remain directly under the project Studio directory")
    a.out = a.asset_root / a.revision
    return a

def collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c

def solid(name, verts, faces, uvs, mat, parent, frame):
    me = bpy.data.meshes.new(name + " / editable")
    me.from_pydata([m(v) for v in verts], [], faces)
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for p, values in zip(me.polygons, uvs, strict=True):
        if isinstance(values, dict):
            values = [values[me.loops[i].vertex_index] for i in p.loop_indices]
        for i, v in zip(p.loop_indices, values, strict=True):
            uv.data[i].uv = v
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    parent.objects.link(obj)
    obj.location = (frame[0], 0., 0.)
    obj.rotation_euler.z = frame[1]
    me.materials.append(mat)
    return obj

def finish_edges(obj, amount, angle):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    mod = obj.modifiers.new("Rounded laser-cut edge, actual geometry", "BEVEL")
    mod.width = amount / 1000
    mod.segments = 3
    mod.limit_method = "ANGLE"
    mod.angle_limit = angle
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)

def steel_blank():
    """Secondary plates are not glued together: opposed faces follow the same real bend."""
    rows = [] # depth, height, unit normal depth/height, half-width
    rc = 8.0  # plan-view toe corners
    for i in range(9):
        t = i * math.pi / 16
        rows.append((D-rc+rc*math.cos(t), MID_Z, 0, -1, W-rc+rc*math.sin(t)))
    rows.append((6, MID_Z, 0, -1, W))
    for i in range(1, ROWS + 1):
        t = -math.pi / 2 - (math.pi / 2) * i / ROWS
        rows.append((6+R*math.cos(t), MID_Z+R+R*math.sin(t), math.cos(t), math.sin(t), W))
    rc = 16.0
    rows.append((6-R, DZ-rc, -1, 0, W))
    for i in range(1, 13):
        t = i * math.pi / 24
        rows.append((6-R, DZ-rc+rc*math.sin(t), -1, 0, W-rc+rc*math.cos(t)))

    verts, faces, uvs = [], [], []
    ls = [0.0]
    for a,b in zip(rows[:-1], rows[1:]):
        ls.append(ls[-1]+math.hypot(a[0]-b[0], a[1]-b[1]))
    for d,z,nd,nz,w in rows:
        verts.extend([(s*w,d+q*T/2*nd,z+q*T/2*nz) for s,q in [(-1,1),(1,1),(1,-1),(-1,-1)]])
    for i in range(len(rows)-1):
        for j in range(4):
            k = (j + 1) % 4
            f = (i*4+j, i*4+k, (i+1)*4+k, (i+1)*4+j)
            faces.append(f)
            def uv(ix):
                r, side = divmod(ix,4)
                x = verts[ix][0]
                U = ((x + 65) / 150) if j in (0,2) else ((side in (0,1))*T/150)
                return ((j % 2)*.5 + U*.45, .02 + ls[r]/ls[-1]*.90)
            uvs.append({v:uv(v) for v in f})
    for k, f in enumerate(((3,2,1,0), tuple(4*(len(rows)-1)+j for j in range(4)))):
        faces.append(f)
        uvs.append([(.02,.95+k*.025),(.4,.95+k*.025),(.4,.967+k*.025),(.02,.967+k*.025)])
    return verts, faces, uvs

def cork_blank():
    # Single bevel-sided pad, inset 4 mm each side, rear edge 5 mm clear of start of bend.
    xy = []
    xmin,xmax,dmin,dmax,r = -57.,57.,11.,113.,7.
    coords = [(xmax-r,dmax-r,0),(xmin+r,dmax-r,90),
              (xmin+r,dmin+r,180),(xmax-r,dmin+r,270)]
    for cx,cy,a in coords:
        for i in range(9):
            t = math.radians(a + i * 11.25)
            xy.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    verts = [(x,y,z) for z in (0., CORK_Z) for x,y in xy]
    n = len(xy)
    faces = [tuple(range(n-1,-1,-1)), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    def cap(f): return [((verts[v][0]+57.)/114., (verts[v][1]-11.)/114.) for v in f]
    uvs = [cap(f) for f in faces[:2]]
    arc = [0.]
    for i in range(n):
        arc.append(arc[-1] + math.dist(xy[i],xy[(i+1)%n]))
    for i in range(n):
        a,b = arc[i]/114,arc[i+1]/114
        uvs.append([(a,.03),(b,.03),(b,.03+CORK_Z/114),(a,.03+CORK_Z/114)])
    return verts, faces, uvs

def mat(name, roughness, color, metal=0.):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (*color,1)
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color,1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metal
    return material, bsdf

def lattice(rng, n, side):
    noise = rng.uniform(-1.,1.,(n,n)).astype(np.float32)
    q = np.arange(side, dtype=np.float32)*(n/side)
    idx = q.astype(np.int32)
    frac = q - idx
    frac = frac*frac*(3.-2.*frac)
    i0,i1 = idx % n,(idx+1) % n
    x,y = frac[None,:],frac[:,None]
    return (1.-y)*((1.-x)*noise[i0[:,None],i0[None,:]]+x*noise[i0[:,None],i1[None,:]])+y*((1.-x)*noise[i1[:,None],i0[None,:]]+x*noise[i1[:,None],i1[None,:]])

def png(path, rgb):
    # Save sRGB RGB pixels for color, untransformed RGB bytes for scalar/normal data.
    w,h = rgb.shape[1],rgb.shape[0]
    a = (np.clip(rgb,0,1)*255.0 + .5).astype(np.uint8)
    data = b"".join(b"\0"+row.tobytes() for row in a)
    def chunk(k,v):
        return struct.pack(">I",len(v))+k+v+struct.pack(">I",zlib.crc32(k+v)&0xffffffff)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(data,4))+chunk(b"IEND",b""))

def pbr_cork(out):
    material,bsdf = mat(PAD,.76,(.42,.26,.13))
    n = 2048
    rng = np.random.default_rng(913706)
    cell = lattice(rng,79,n)
    grain = lattice(rng,181,n)
    fines = lattice(rng,413,n)
    dark = np.clip((-cell-.16)*.90,0.,.5)
    c = np.asarray([.74,.56,.37],dtype=np.float32)
    tint = (1. + .096*cell + .049*grain + .026*fines - .44*dark)[...,None]
    height = .39*cell + .27*grain + .06*fines - .49*dark
    gx = (np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*.35
    gy = (np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*.35
    s = np.sqrt(1.+gx*gx+gy*gy)
    normal = np.stack((.5-.5*gx/s,.5+.5*gy/s,.5+.5/s),axis=-1)
    roughness = np.clip(.76 + .06*cell+.03*grain + .1*dark,.62,.89)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    normal_map = nodes.new("ShaderNodeNormalMap")
    normal_map.uv_map = "UVMap"
    sep = nodes.new("ShaderNodeSeparateColor")
    with tempfile.TemporaryDirectory(prefix="_h001",dir=out) as scratch:
        images = {}
        path = Path(scratch)
        for key, rgb, is_data in [
             ("BaseColor",c*tint,False),
             ("Roughness",np.broadcast_to(roughness[...,None],normal.shape),True),
             ("Normal",normal,True)]:
            file = path / ("Cork_"+key+".png")
            png(file,rgb)
            img = bpy.data.images.load(str(file),check_existing=False)
            img.name = "H001 • Cork " + key
            if is_data:
                img.colorspace_settings.name = "Non-Color"
            img.pack()
            img.filepath = "//"+file.name
            tex = nodes.new("ShaderNodeTexImage")
            tex.label = "Cork • 114 mm tile • "+key
            tex.image = img
            images[key] = tex
    links.new(images["BaseColor"].outputs["Color"],bsdf.inputs["Base Color"])
    links.new(images["Roughness"].outputs["Color"],sep.inputs["Color"])
    links.new(sep.outputs["Green"],bsdf.inputs["Roughness"])
    links.new(images["Normal"].outputs["Color"],normal_map.inputs["Color"])
    links.new(normal_map.outputs["Normal"],bsdf.inputs["Normal"])
    return material

def build(a):
    # Existing output is never altered. Repo tracks only the generator and index.
    a.asset_root.mkdir(parents=True,exist_ok=True)
    ignore = a.asset_root / ".gitignore"
    if not ignore.exists():
        with ignore.open("x",encoding="ascii") as f: f.write("*\n")
    if ignore.read_text(encoding="ascii").strip() != "*":
        raise RuntimeError("local-only .gitignore policy not present")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    assets = collection(ID+" Caldera bookend pair",scene.collection)
    assets["reference_1"],assets["reference_2"] = REFS
    assets["design"] = "Powder coated laser-cut and brake-bent 2.6 mm steel / removable cork; pair is one asset category"
    powder,_ = mat(OUTER,.40,(.36,.299,.247))
    cork = pbr_cork(a.out)
    for side, frame in SIDES.items():
        cc = collection(ID+" "+side,assets)
        sheet = solid(side+"_Steel_2p6mm",*steel_blank(),powder,cc,frame)
        for p in sheet.data.polygons:
            # Smooth only the actual formed arc and the transition endpoints.
            p.use_smooth = (p.index % 4 in (0,2) and 8*4 <= p.index < (10+ROWS)*4)
        sheet["sheet_mm"] = T
        sheet["inside_bend_mm"] = R-T/2
        finish_edges(sheet,.24,.32)
        pad = solid(side+"_Cork_1p8mm",*cork_blank(),cork,cc,frame)
        pad["ground_z_mm"] = 0.
        finish_edges(pad,.17,.46)
    validate_scene("before export")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                              export_materials="EXPORT",export_image_format="AUTO")

def load(out, fmt):
    f = out / (ID+"."+fmt)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def gltf_checks(file):
    with file.open("rb") as f:
        magic,version,length = struct.unpack("<4sII",f.read(12))
        n,chunk = struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or version!=2 or chunk!=b"JSON" or file.stat().st_size!=length:
            raise ValueError("Invalid GLB header")
        doc = json.loads(f.read(n))
    if len(doc.get("meshes",[])) != 4 or any("uri" in a for a in doc.get("buffers",[])):
        raise ValueError("Separate meshes and self-contained GLB required")
    images = doc.get("images",[])
    if len(images)<3 or any("bufferView" not in a for a in images):
        raise ValueError("Embedded BaseColor, Normal, and Roughness maps required")
    pads = [a for a in doc.get("materials",[]) if "cork" in a.get("name","").lower()]
    if len(pads)!=1:
        raise ValueError("Cork material is missing")
    pbr = pads[0].get("pbrMetallicRoughness",{})
    if "normalTexture" not in pads[0] or not pbr.keys() >= {"baseColorTexture","metallicRoughnessTexture"}:
        raise ValueError("Cork is not carrying the intended linked maps")
    return len(images)

def ray(obj,p,q):
    inv = obj.matrix_world.inverted()
    local = inv @ Vector(p)
    v = inv.to_3x3() @ Vector(q)
    hit,pos,_,_ = obj.ray_cast(local,v.normalized(),distance=.30)
    if not hit:
        raise ValueError(f"{obj.name} missing expected thickness/bearing hit at {p}")
    return obj.matrix_world @ pos

def near(a,b,tolerance,label):
    if abs(a-b)>tolerance:
        raise ValueError(f"{label}: {a:.7f}, expected {b:.7f}")

def validate_scene(label):
    obs = [o for o in bpy.context.scene.objects if o.type=="MESH"]
    if len(obs)!=4 or any(o.type in {"LIGHT","CAMERA"} for o in bpy.context.scene.objects):
        raise ValueError("Expected asset-only pair: four meshes, no studio")
    items = []
    for ob in sorted(obs,key=lambda x:x.name):
        bm = bmesh.new()
        try:
            bm.from_mesh(ob.data)
            bm.transform(ob.matrix_world)
            n0 = sum(not e.is_manifold for e in bm.edges)
            if n0 and label == "glb":
                bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            open_edges = sum(not e.is_manifold for e in bm.edges)
            degenerate = sum(f.calc_area()<=1e-14 for f in bm.faces)
            vol = bm.calc_volume(signed=True)
            if open_edges or degenerate or vol <= 0 or not ob.data.uv_layers or not len(ob.data.materials):
                raise ValueError(f"{ob.name} open {open_edges} degenerate {degenerate} volume {vol}")
            lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
            hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
            items.append({"part":ob.name,"raw_open_edges":n0,"welded_open_edges":open_edges,
                          "degenerate_faces":degenerate,"positive_volume_m3":vol,
                          "extent_mm":[round(1000*(hi[i]-lo[i]),3) for i in range(3)]})
        finally:
            bm.free()
    left_x = max((ob.matrix_world @ v.co).x for ob in obs if ob.name.startswith("Left_") for v in ob.data.vertices)
    right_x = min((ob.matrix_world @ v.co).x for ob in obs if ob.name.startswith("Right_") for v in ob.data.vertices)
    pair_gap = 1000*(right_x-left_x)
    near(pair_gap,8.,.12,"gap between non-overlapping aligned toes")
    folds = []
    for side,(off,theta) in SIDES.items():
        steel = next(o for o in obs if o.name.startswith(side+"_Steel"))
        cork = next(o for o in obs if o.name.startswith(side+"_Cork"))
        def pt(x,d,z):
            x,d,z = m((x,d,z))
            return (off + x*math.cos(theta)-d*math.sin(theta),x*math.sin(theta)+d*math.cos(theta),z)
        for x in (-36,0,36):
            for d in (28,58,92):
                bottom = ray(cork,pt(x,d,-6),(0,0,1)).z
                top = ray(cork,pt(x,d,9),(0,0,-1)).z
                metal_bottom = ray(steel,pt(x,d,-6),(0,0,1)).z
                metal_top = ray(steel,pt(x,d,9),(0,0,-1)).z
                near(bottom,0.,.00003,side+" floor")
                near(top-metal_bottom,0.,.00003,side+" cork bond plane")
                near(metal_top-metal_bottom,T/1000,.00003,side+" gauge")
        arc_thickness = []
        for degrees in (-107,-126,-151,-169):
            t = math.radians(degrees)
            u,v = math.cos(t),math.sin(t)
            p0 = pt(0,6+13*u,MID_Z+R+13*v)
            p1 = pt(0,6+1*u,MID_Z+R+1*v)
            a = ray(steel,p0,Vector(p1)-Vector(p0))
            b = ray(steel,p1,Vector(p0)-Vector(p1))
            mm = (a-b).length*1000
            near(mm,T,.035,side+" bend gauge")
            arc_thickness.append(round(mm,4))
        folds.append({"side":side,"support_and_gauge_samples":9,"fold_thickness_mm":arc_thickness})
    return {"format":label,"passed":True,"parts":items,"toe_gap_mm":round(pair_gap,3),"checks":folds}

def audit(a):
    load(a.out,a.format)
    info = validate_scene(a.format)
    if a.format=="glb":
        info["embedded_images"] = gltf_checks(a.out/(ID+".glb"))
    else:
        imgs = [i for i in bpy.data.images if i.name.startswith("H001") and "Cork" in i.name]
        if len(imgs)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in imgs):
            raise ValueError("Missing packed native texture data")
        info["packed_images"] = len(imgs)
    print("H001 QA " + json.dumps(info,ensure_ascii=False),flush=True)

def aim(ob,focus):
    ob.rotation_euler = (Vector(focus)-ob.location).to_track_quat("-Z","Y").to_euler()

def render(a):
    dest = a.out / f"{a.format}-{a.view}-{a.size}.png"
    if dest.exists():
        raise FileExistsError(dest)
    load(a.out,a.format)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = True
    if a.device=="OPTIX":
        pref = bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type = "OPTIX"
        pref.refresh_devices()
        optix = [dev for dev in pref.devices if dev.type=="OPTIX"]
        if not optix:
            raise RuntimeError("No OptiX device; pass --device CPU only if desired")
        for dev in pref.devices:
            dev.use = (dev.type=="OPTIX")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
    scene.render.resolution_x = a.size
    scene.render.resolution_y = round(a.size*.75)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    floor = bpy.context.object
    paint,_ = mat("Render only • matte background",.81,(.52,.49,.444))
    floor.data.materials.append(paint)
    world = bpy.data.worlds.new("Render only • calm studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.38,.44,.53,1.)
    bg.inputs["Strength"].default_value = .27
    for xyz,power,size,col in (
          ((-.36,-.27,.66),25.,.47,(1.,.934,.847)),
          (( .31, .38,.40),17.,.27,(1.,.957,.900)),
          (( .32,-.32,.30), 9.,.34,(.861,.911,1.))):
        bpy.ops.object.light_add(type="AREA",location=xyz)
        light = bpy.context.object
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = col
        aim(light,(0,0,.06))
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = "ORTHO"
    if a.view=="hero":
        cam.location = (.34,-.50,.37)
        focus,scale = (0,0,.072),.339
    elif a.view=="back":
        cam.location = (-.32,.47,.28)
        focus,scale = (0,0,.069),.341
    else:
        cam.location = (-.19,-.44,.069)
        focus,scale = (-.091,-.048,.016),.093
    cam.data.clip_start = .001
    cam.data.ortho_scale = scale
    aim(cam,focus)
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a = args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
