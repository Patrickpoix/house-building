"""Load actual deliverables; audit surfaces and render on RTX without saving lights into assets."""
import json
from pathlib import Path
import sys
import struct
import time

import bpy
import bmesh
from mathutils import Vector

ROOT = Path.cwd() if (Path.cwd()/"scripts"/"texture_a019_study.py").is_file() else Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio_views import CAMERAS
from studio_plates import PLATES


def audit(scene, flag):
    rows = []
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        me = obj.data
        geom = bmesh.new()
        geom.from_mesh(me)
        geom.transform(obj.matrix_world)
        # Flat normals can split a glTF primitive at every sharp corner. Retain the raw
        # count and check position continuity on this temporary mesh only, never the asset.
        raw_open = sum(not e.is_manifold for e in geom.edges)
        if flag == "glb" and raw_open == len(me.loops) == len(me.vertices):
            bmesh.ops.remove_doubles(geom,verts=list(geom.verts),dist=1e-9)
            print("POSITION CHECK", obj.name, raw_open, len(geom.verts), flush=True)
        bad = sum(not e.is_manifold for e in geom.edges)
        zero = sum(f.calc_area()<1e-13 for f in geom.faces)
        volume = geom.calc_volume(signed=True)
        points = [v.co for v in geom.verts]
        lo = [round(min(p[j] for p in points),6) for j in range(3)]
        hi = [round(max(p[j] for p in points),6) for j in range(3)]
        rows.append(dict(name=obj.name, verts=len(points), faces=len(geom.faces),
                         raw_open=raw_open, nonmanifold=bad, area_zero=zero, volume=volume, lo=lo, hi=hi,
                         uv=bool(me.uv_layers),material=me.materials[0].name))
        geom.free()
    print("QA",flag,len(rows),sum(r["verts"] for r in rows),
          "open",sum(r["nonmanifold"] for r in rows),"zero",sum(r["area_zero"] for r in rows),
          "negative",[r["name"] for r in rows if r["volume"] <= 0], flush=True)
    if not rows or any(r["nonmanifold"] or r["area_zero"] or r["volume"] <= 0 or not r["uv"] for r in rows):
        raise ValueError("Invalid mesh or missing UV")
    return rows


def load(out, asset, mode):
    file = out/(asset+"."+mode)
    if mode == "blend":
        bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
        print("PACKED", [(i.name,tuple(i.size),bool(i.packed_file)) for i in bpy.data.images
                         if i.source=="FILE"], flush=True)
    else:
        with file.open("rb") as fp:
            magic,ver,total,length,kind = struct.unpack("<4sIIII",fp.read(20))
            assert magic==b"glTF" and ver==2 and total==file.stat().st_size
            doc = json.loads(fp.read(length))
            print("EMBED",len(doc.get("images", [])),[(m["name"],"normalTexture" in m,
                  "metallicRoughnessTexture" in m["pbrMetallicRoughness"])
                  for m in doc["materials"]],flush=True)
            assert all("bufferView" in i for i in doc.get("images",[]))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=True)
    return bpy.context.scene


def orient(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def studio(scene):
    bpy.ops.mesh.primitive_plane_add(size=200)
    backdrop = bpy.context.object
    mat = bpy.data.materials.new("Temporary - matte gray")
    mat.use_nodes = True
    inputs = mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (.426,.426,.412,1)
    inputs["Roughness"].default_value = .87
    backdrop.data.materials.append(mat)
    for pos,power,size,width,tint in (((-1.12,-.57,1.57),102,1.16,.92,(1,.954,.896)),
                                     ((.87,1.04,1.1),60,.64,1.15,(.858,.926,1)),
                                     ((1.12,-1.52,.65),20,.92,.82,(1,1,1))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.size=size
        ob.data.size_y=width
        ob.data.energy=power
        ob.data.color=tint
        orient(ob,(0,0,.22))
    world=bpy.data.worlds.new("Temporary - neutral")
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.173,.194,.22,1)
    bpy.ops.object.camera_add()
    camera=bpy.context.object
    camera.data.clip_start=.003
    camera.data.clip_end=200
    scene.camera=camera
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=="OPTIX" and "RTX" in dev.name
    active=[(d.name,d.type) for d in prefs.devices if d.use]
    assert active, "OptiX GPU required"
    scene.cycles.device="GPU"
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.009
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    print("RENDER ENGINE",scene.render.engine,scene.cycles.device,active,flush=True)
    return camera


def seamless_backdrop():
    """Temporary curved reflector for low-angle furniture views; no horizon in frame."""
    from math import cos, sin, pi
    profile=[(2.55+1.35*sin(k*pi/48),1.35*(1-cos(k*pi/48))) for k in range(25)]
    profile.append((3.9,5.8))
    n=81
    points=[(r*cos((i-40)*pi/90),r*sin((i-40)*pi/90),z)
            for r,z in profile for i in range(n)]
    faces=[(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1)
           for j in range(len(profile)-1) for i in range(n-1)]
    mesh=bpy.data.meshes.new("Temporary cove")
    mesh.from_pydata(points,[],faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth=True
    obj=bpy.data.objects.new("Temporary cove",mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials["Temporary - matte gray"])
    return obj


def main(asset,version,mode,size,samples,*views):
    assert mode in ("blend","glb") and asset.isascii() and asset.replace("-","").isalnum()
    assert version.startswith("r") and version[1:].isdigit()
    family=asset.removesuffix("-on")
    label=mode+("-on" if family!=asset else "")
    out=ROOT/"assets"/"Studio"/family/version
    scene=load(out,asset,mode)
    rows=audit(scene,mode)
    receipt=out/("audit-"+label+".json")
    if not receipt.exists():
        receipt.write_text(json.dumps(rows,indent=1),encoding="utf8")
    if not views:
        return
    reversible=family in ("Orin-U01","Solana-W02")
    if reversible:
        from mathutils import Matrix
        poses=[(o,o.matrix_world.copy()) for o in scene.objects if o.type=="MESH"]
        flip=Matrix.Diagonal((1.,-1.,-1.,1.))
        flip.translation.z=max(row["hi"][2] for row in rows)+.000001
    if family=="Sotto-I03":
        sys.path.append(str(ROOT/"scripts"))
        from tempo import swing
        move_arm=swing(scene)
    camera=studio(scene)
    if family=="Fenestra-B05":
        # Rake across the ribs instead of placing the highlight over half the blade.
        for ob in scene.objects:
            if ob.type=="LIGHT":
                if ob.location.x<0.:
                    ob.location=(-1.53,-.81,1.09)
                    ob.data.size=.69
                    ob.data.size_y=1.42
                orient(ob,(.0,.072,.681))
    if family=="Melea-B08":
        # Small bounce card under the bell to reveal the six nectar grooves.
        bpy.ops.object.light_add(type="AREA",location=(.076,-.013,.118))
        patch=bpy.context.object
        patch.data.energy=.412
        patch.data.size=.066
        orient(patch,(.044,.0,.231))
    if family=="Corol-B04":
        # A low front fill for the calyx and the faces turned away from the key.
        bpy.ops.object.light_add(type="AREA",location=(-.24,-.46,.081))
        soft=bpy.context.object
        soft.data.energy=3.4
        soft.data.size=.422
        orient(soft,(.004,-.003,.299))
    if family in ("Echo-V01","Noria-V02","Delta-V03"):
        backdrop=bpy.data.materials["Temporary - matte gray"].node_tree.nodes["Principled BSDF"]
        backdrop.inputs["Base Color"].default_value=(.094,.117,.137,1.)
        scene.cycles.max_bounces=16
        scene.cycles.transmission_bounces=13
        scene.cycles.glossy_bounces=9
        for ob in scene.objects:
            if ob.type=="LIGHT":
                orient(ob,(0.,0.,.07))
                if ob.location.x<0.:
                    ob.data.size=.38
                    ob.data.size_y=1.88
        for location,height,width,energy in (((-.43,.69,.43),.68,.174,4.5),
                                             ((.62,-.11,.19),.76,.059,2.6)):
            bpy.ops.object.light_add(type="AREA",location=location)
            ob=bpy.context.object
            ob.data.shape="RECTANGLE"
            ob.data.energy=energy
            ob.data.size,ob.data.size_y=width,height
            orient(ob,(0.,0.,.058))
        # Black flags shape refractions along the flutes. These never enter
        # the deliverable, cast shadows or appear directly in camera.
        card=bpy.data.materials.new("Temporary - glass flags")
        card.use_nodes=True
        card.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.012,.014,.018,1)
        for x in (-.173,.065):
            bpy.ops.mesh.primitive_plane_add(size=1,location=(x,.154,.086),rotation=(1.570796,0.,0.))
            flag=bpy.context.object
            flag.scale=(.044,.42,1.)
            flag.visible_camera=flag.visible_shadow=flag.visible_diffuse=False
            flag.data.materials.append(card)
        if family=="Noria-V02":
            for light in scene.objects:
                if light.type=="LIGHT" and light.data.energy==20:
                    light.data.size=.175
                    light.data.size_y=1.15
                    light.data.energy=5.7
                    light.location=(1.72,-.66,.67)
                    orient(light,(.0,.0,.083))
        removable=[(o,o.hide_render) for o in scene.objects if o.name in
                   ("Cut stopper","Plug","Lip gasket","Stopper foot","Grip","Stem seat","Finial bed")]
        if family=="Echo-V01":
            assert len(removable)==7
    neutral=family in PLATES or family in ("Orin-U01","Cove-S02","Lyris-B03","Nacre-C01","Arundo-W01","Kora-T02","Corol-B04","Virel-M01","Serein-T03","Lento-S03","Fenestra-B05","Dorsal-D01","Cirrus-T04","Scribe-I02","Jacana-B06","Shoal-S04","Dovetail-M02","Nerita-B07","Solana-W02","Sotto-I03")
    if neutral:
        mat=bpy.data.materials["Temporary - matte gray"]
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.122,.14,.145,1)
        for o in scene.objects:
            if o.type=="LIGHT" and o.data.energy>25:
                o.data.energy*=.72
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.73
    if family=="Dovetail-M02":
        # Narrow reflection to read the groove bands on a nearly black face.
        bpy.ops.object.light_add(type="AREA",location=(-.64,.73,.66))
        strip=bpy.context.object
        strip.data.shape="RECTANGLE"
        strip.data.size=.068
        strip.data.size_y=.82
        strip.data.energy=2.44
        orient(strip,(-.073,-.049,.096))
    if family=="Maris-G01":
        # Bring the key along the grain, away from the top of the sloping panel.
        key=max((o for o in scene.objects if o.type=="LIGHT"),key=lambda o:o.data.energy)
        base_key=key.location.copy(),key.data.size,key.data.size_y
    if family=="Sirocco-W03":
        for o in scene.objects:
            if o.type=="LIGHT":
                o.location*=2.1
                o.data.size*=2.1
                o.data.size_y*=2.1
                o.data.energy*=4.41
    fill=[(obj.data,obj.data.energy) for obj in scene.objects if obj.type=="LIGHT"]
    cove=None
    scene.render.resolution_x=int(size)
    scene.render.resolution_y=int(size)*3//4
    scene.cycles.samples=int(samples)
    for view in views:
        target=out/f"{label}-{view}-{size}.png"
        if target.exists():
            raise FileExistsError(str(target))
        pos,look,lens=PLATES.get(family,CAMERAS)[view]
        if family=="Maris-G01":
            key.location,key.data.size,key.data.size_y=(
                base_key if view=="gusset" else ((-1.76,-.87,.91),.87,1.41))
            orient(key,(0,0,.142))
        if family=="Lepal-B02":
            for light,energy in fill:
                light.energy=energy*(.69 if view=="spray" and energy==20 else .43)
            scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.495
            studio_mat=bpy.data.materials["Temporary - matte gray"]
            studio_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(
                .120,.141,.144,1)
        if family=="Tide-L01":
            # Matched studio light and exposure in both states; only the asset changes.
            for light,energy in fill:
                light.energy=energy*(.019 if view=="halo" else .21)
            scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=(
                .032 if view=="halo" else .29)
        if (neutral or family in ("Lepal-B02","Pinna-H01","Maris-G01","Echo-V01","Noria-V02","Delta-V03")
                or view in ("sling","profile","back","fold","stud","lantern","halo","pleat","socket")):
            from math import atan2
            if cove is None:
                cove=seamless_backdrop()
            cove.rotation_euler.z=atan2(look[1]-pos[1],look[0]-pos[0])
        if reversible:
            # Temporary underside view; never change the saved asset.
            for ob,source in poses:
                ob.matrix_world=flip@source if view in ("reversebody","gear","inband","hatform") else source
        if family=="Echo-V01":
            for obj,source in removable:
                obj.hide_render=source or view=="cavity"
        if family=="Delta-V03":
            scene.objects["Cork ball"].hide_render=view in ("bore","sip")
        if family=="Sotto-I03":
            move_arm({"offbeat":30.,"pulse":-24.}.get(view,0.))
        camera.location=pos
        camera.data.lens=lens
        orient(camera,look)
        scene.render.filepath=str(target)
        start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("SAVED",target.name,round(time.perf_counter()-start,2),flush=True)


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
